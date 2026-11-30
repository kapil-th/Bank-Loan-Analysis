
"""
Bank Loan Analytics - single-file Flask backend.

Expected CSVs:
    finance_1.csv (loan details)
    finance_2.csv (repayment/status)

Install:
    python -m pip install flask pandas mysql-connector-python python-dotenv flask-cors

Run:
    python app.py
"""

from pathlib import Path
import os
import re
import math

import pandas as pd
from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "Dataset"
DATA_DIR.mkdir(exist_ok=True)

app = Flask(__name__, static_folder=".", static_url_path="")

app.config["MAX_CONTENT_LENGTH"] = 100 * 1024 * 1024

# Enable CORS for VS Code Live Server
CORS(
    app,
    resources={
        r"/api/*": {
            "origins": [
                "http://127.0.0.1:5500",
                "http://localhost:5500"
            ]
        }
    }
)

DATA = pd.DataFrame()


# --------------------------------------------------
# COLUMN ALIASES
# --------------------------------------------------

ALIASES = {
    "id": ["id", "loan_id"],
    "loan_amount": [
        "loan_amnt", "funded_amnt", "loan_amount", "funded_amount"
    ],
    "funded_amount": [
        "funded_amnt", "funded_amnt_inv", "funded_amount", "loan_amnt"
    ],
    "interest_rate": ["int_rate", "interest_rate"],
    "dti": ["dti"],
    "grade": ["grade"],
    "sub_grade": ["sub_grade", "subgrade"],
    "purpose": ["purpose", "loan_purpose"],
    "home_ownership": ["home_ownership", "homeownership"],
    "verification_status": ["verification_status", "verified_status"],
    "state": ["addr_state", "state"],
    "issue_date": ["issue_d", "issue_date", "issueDate"],
    "status": ["loan_status", "status"],
    "total_payment": ["total_pymnt", "total_payment", "amount_received"],
    "charged_off_amount": [
        "total_rec_prncp", "charged_off_amount", "chargeoff_amount"
    ],
    "annual_income": ["annual_inc", "annual_income"],
    "emp_length": ["emp_length", "employment_length"],
}


# --------------------------------------------------
# DATA CLEANING FUNCTIONS
# --------------------------------------------------

def clean_col(name):
    return re.sub(
        r"[^a-z0-9_]",
        "",
        str(name).strip().lower().replace(" ", "_")
    )


def normalize_columns(df):
    df = df.copy()
    df.columns = [clean_col(c) for c in df.columns]
    return df


def find_col(df, logical):
    for candidate in ALIASES.get(logical, [logical]):
        c = clean_col(candidate)

        if c in df.columns:
            return c

    return None


def safe_num(series):
    return pd.to_numeric(
        series.astype(str)
        .str.replace(r"[$,%]", "", regex=True)
        .str.replace(",", "", regex=False),
        errors="coerce"
    )


# --------------------------------------------------
# CSV PROCESSING
# --------------------------------------------------

def load_and_prepare(file1, file2):

    a = normalize_columns(
        pd.read_csv(file1, low_memory=False)
    )

    b = normalize_columns(
        pd.read_csv(file2, low_memory=False)
    )

    aid = find_col(a, "id")
    bid = find_col(b, "id")

    if not aid or not bid:
        raise ValueError(
            "Both CSV files must contain a common loan ID column "
            "named id or loan_id."
        )

    if aid != "id":
        a = a.rename(columns={aid: "id"})

    if bid != "id":
        b = b.rename(columns={bid: "id"})

    a["id"] = a["id"].astype(str).str.strip()
    b["id"] = b["id"].astype(str).str.strip()

    a = a.drop_duplicates(subset=["id"], keep="last")
    b = b.drop_duplicates(subset=["id"], keep="last")

    # Avoid duplicate non-key column names.
    overlap = (set(a.columns) & set(b.columns)) - {"id"}

    b = b.rename(
        columns={c: f"{c}_repay" for c in overlap}
    )

    df = a.merge(b, on="id", how="left")

    # Create canonical columns.
    for logical in ALIASES:

        col = find_col(df, logical)

        if col and col != logical:
            if logical not in df.columns:
                df[logical] = df[col]

    # Convert numeric columns.
    numeric_columns = [
        "loan_amount",
        "funded_amount",
        "interest_rate",
        "dti",
        "total_payment",
        "charged_off_amount",
        "annual_income"
    ]

    for col in numeric_columns:
        if col in df.columns:
            df[col] = safe_num(df[col])

    if "funded_amount" not in df.columns and "loan_amount" in df.columns:
        df["funded_amount"] = df["loan_amount"]

    if "loan_amount" not in df.columns and "funded_amount" in df.columns:
        df["loan_amount"] = df["funded_amount"]

    if "status" not in df.columns:
        raise ValueError(
            "Could not find loan status column. "
            "Expected loan_status or status."
        )

    if "total_payment" not in df.columns:
        df["total_payment"] = 0

    if "interest_rate" not in df.columns:
        df["interest_rate"] = pd.NA

    if "dti" not in df.columns:
        df["dti"] = pd.NA

    for col in [
        "grade",
        "purpose",
        "state",
        "home_ownership",
        "verification_status",
        "issue_date"
    ]:
        if col not in df.columns:
            df[col] = "Unknown"

    df["status"] = (
        df["status"].fillna("Unknown").astype(str).str.strip()
    )

    for col in [
        "grade",
        "purpose",
        "state",
        "home_ownership",
        "verification_status"
    ]:
        df[col] = (
            df[col].fillna("Unknown").astype(str).str.strip()
        )

    df["issue_date_parsed"] = pd.to_datetime(
        df["issue_date"],
        errors="coerce"
    )

    return df


# --------------------------------------------------
# MYSQL DATABASE
# --------------------------------------------------

def mysql_enabled():
    return all(
        os.getenv(k)
        for k in ["DB_HOST", "DB_USER", "DB_NAME"]
    )


def persist_mysql(df):

    if not mysql_enabled():
        return (
            "MySQL credentials not configured; "
            "data loaded in application memory only."
        )

    conn = None
    cur = None

    try:
        import mysql.connector

        conn = mysql.connector.connect(
            host=os.getenv("DB_HOST"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME")
        )

        cur = conn.cursor()

        cur.execute("""
            CREATE TABLE IF NOT EXISTS loan_analytics (
                id VARCHAR(80) PRIMARY KEY,
                grade VARCHAR(20),
                purpose VARCHAR(100),
                state VARCHAR(10),
                status VARCHAR(80),
                home_ownership VARCHAR(40),
                verification_status VARCHAR(50),
                loan_amount DECIMAL(18,2),
                funded_amount DECIMAL(18,2),
                interest_rate DECIMAL(8,3),
                dti DECIMAL(10,3),
                total_payment DECIMAL(18,2),
                issue_date VARCHAR(40)
            )
        """)

        cur.execute("DELETE FROM loan_analytics")

        cols = [
            "id",
            "grade",
            "purpose",
            "state",
            "status",
            "home_ownership",
            "verification_status",
            "loan_amount",
            "funded_amount",
            "interest_rate",
            "dti",
            "total_payment",
            "issue_date"
        ]

        insert = (
            "INSERT INTO loan_analytics ("
            + ",".join(cols)
            + ") VALUES ("
            + ",".join(["%s"] * len(cols))
            + ")"
        )

        records = []

        for _, row in df.iterrows():

            vals = []

            for col in cols:

                v = row.get(col)

                if pd.isna(v):
                    v = None

                elif col in [
                    "loan_amount",
                    "funded_amount",
                    "interest_rate",
                    "dti",
                    "total_payment"
                ]:
                    v = float(v)

                else:
                    v = str(v)[:500]

                vals.append(v)

            records.append(tuple(vals))

        if records:
            cur.executemany(insert, records)

        conn.commit()

        return f"Imported {len(records):,} rows into MySQL."

    except Exception as e:

        if conn:
            conn.rollback()

        raise RuntimeError(f"MySQL import failed: {e}")

    finally:

        if cur:
            cur.close()

        if conn and conn.is_connected():
            conn.close()


# --------------------------------------------------
# FILTERING AND HELPER FUNCTIONS
# --------------------------------------------------

def filtered_df(args):

    df = DATA.copy()

    mapping = {
        "grade": "grade",
        "status": "status",
        "purpose": "purpose",
        "state": "state"
    }

    for param, col in mapping.items():

        val = args.get(param)

        if val and col in df.columns:
            df = df[df[col].astype(str) == val]

    return df


def num_or_none(v):

    try:
        if pd.isna(v) or not math.isfinite(float(v)):
            return None

        return float(v)

    except Exception:
        return None


def group_counts(df, col):

    if col not in df:
        return {"labels": [], "values": []}

    s = (
        df[col]
        .fillna("Unknown")
        .astype(str)
        .value_counts()
        .head(12)
    )

    return {
        "labels": s.index.tolist(),
        "values": [int(x) for x in s.values]
    }


def group_sum(df, group, metric):

    if group not in df or metric not in df:
        return {"labels": [], "values": []}

    x = (
        df.groupby(group, dropna=False)[metric]
        .sum(min_count=1)
        .sort_values(ascending=False)
        .head(12)
    )

    return {
        "labels": [str(i) for i in x.index],
        "values": [num_or_none(v) or 0 for v in x.values]
    }


def rate_by(df, col):

    if col not in df or "status" not in df:
        return {"labels": [], "values": []}

    x = (
        df.assign(
            _bad=df["status"]
            .astype(str)
            .str.lower()
            .eq("charged off")
        )
        .groupby(col, dropna=False)["_bad"]
        .mean()
        .sort_values(ascending=False)
        .head(12)
        * 100
    )

    return {
        "labels": [str(i) for i in x.index],
        "values": [round(float(v), 2) for v in x.values]
    }


# --------------------------------------------------
# FRONTEND HOME ROUTE
# --------------------------------------------------

@app.get("/")
def home():
    return send_file(BASE_DIR / "index.html")


# --------------------------------------------------
# DASHBOARD API
# --------------------------------------------------

@app.get("/api/dashboard")
def dashboard():

    if DATA.empty:
        return jsonify({
            "loaded": False,
            "kpis": {},
            "charts": {},
            "filters": {},
            "insights": [
                "Upload finance_1.csv and finance_2.csv to begin."
            ]
        })

    df = filtered_df(request.args)

    status = df["status"].astype(str).str.lower()

    kpis = {
        "applications": int(df["id"].nunique()),
        "funded_amount": num_or_none(df["funded_amount"].sum()),
        "amount_received": num_or_none(df["total_payment"].sum()),
        "avg_interest_rate": num_or_none(df["interest_rate"].mean()),
        "avg_dti": num_or_none(df["dti"].mean()),
        "fully_paid": int(status.eq("fully paid").sum()),
        "current": int(status.eq("current").sum()),
        "charged_off": int(status.eq("charged off").sum())
    }

    monthly = {"labels": [], "values": []}

    dates = df["issue_date_parsed"].dropna()

    if not dates.empty:

        temp = df.loc[dates.index].copy()

        temp["_month"] = (
            temp["issue_date_parsed"]
            .dt.to_period("M")
            .astype(str)
        )

        x = (
            temp.groupby("_month")["id"]
            .nunique()
            .sort_index()
        )

        monthly = {
            "labels": x.index.tolist(),
            "values": [int(v) for v in x.values]
        }

    all_filters = {}

    for col, key in [
        ("grade", "grades"),
        ("status", "statuses"),
        ("purpose", "purposes"),
        ("state", "states")
    ]:

        all_filters[key] = (
            sorted(DATA[col].dropna().astype(str).unique().tolist())[:150]
            if col in DATA
            else []
        )

    insights = []

    if len(df):

        gr = rate_by(df, "grade")

        if gr["labels"]:
            insights.append(
                f"Grade {gr['labels'][0]} has the highest observed "
                f"charged-off rate ({gr['values'][0]}%) "
                "among displayed grades."
            )

        if kpis["applications"]:
            insights.append(
                f"{kpis['charged_off']:,} of "
                f"{kpis['applications']:,} loans are charged off "
                f"({kpis['charged_off'] / kpis['applications'] * 100:.2f}%)."
            )

        if kpis["funded_amount"] is not None:
            insights.append(
                f"Filtered portfolio funded amount is "
                f"{kpis['funded_amount']:,.2f}."
            )

    return jsonify({
        "loaded": True,
        "kpis": kpis,
        "charts": {
            "monthly": monthly,
            "status": group_counts(df, "status"),
            "grade": group_counts(df, "grade"),
            "purpose": group_sum(df, "purpose", "funded_amount")
        },
        "filters": all_filters,
        "insights": insights
    })


# --------------------------------------------------
# RISK ANALYSIS API
# --------------------------------------------------

@app.get("/api/risk")
def risk():

    if DATA.empty:
        return jsonify({
            "overall_rate": None,
            "charged_off_amount": 0,
            "top_grade": None,
            "by_grade": {"labels": [], "values": []},
            "by_verification": {"labels": [], "values": []},
            "by_purpose": {"labels": [], "values": []}
        })

    df = filtered_df(request.args)

    bad = (
        df["status"]
        .astype(str)
        .str.lower()
        .eq("charged off")
    )

    overall = bad.mean() * 100 if len(df) else None

    amount = (
        df.loc[bad, "funded_amount"].sum()
        if "funded_amount" in df
        else 0
    )

    by = rate_by(df, "grade")

    return jsonify({
        "overall_rate": (
            round(float(overall), 2)
            if overall is not None
            else None
        ),
        "charged_off_amount": num_or_none(amount),
        "top_grade": by["labels"][0] if by["labels"] else None,
        "by_grade": by,
        "by_verification": rate_by(df, "verification_status"),
        "by_purpose": group_sum(
            df[bad],
            "purpose",
            "funded_amount"
        )
    })


# --------------------------------------------------
# BREAKDOWN API
# --------------------------------------------------

@app.get("/api/breakdowns")
def breakdowns():

    if DATA.empty:
        return jsonify({
            "funded_grade": {"labels": [], "values": []},
            "home": {"labels": [], "values": []},
            "verification": {"labels": [], "values": []}
        })

    df = filtered_df(request.args)

    return jsonify({
        "funded_grade": group_sum(
            df, "grade", "funded_amount"
        ),
        "home": group_counts(
            df, "home_ownership"
        ),
        "verification": group_counts(
            df, "verification_status"
        )
    })


# --------------------------------------------------
# LOAN TABLE API
# --------------------------------------------------

@app.get("/api/loans")
def loans():

    if DATA.empty:
        return jsonify({
            "rows": [],
            "page": 1,
            "pages": 0,
            "total": 0
        })

    df = filtered_df(request.args)

    search = request.args.get("search", "").strip()

    if search:

        df = df[
            df["id"].astype(str).str.contains(
                search, case=False, na=False
            )
            |
            df["status"].astype(str).str.contains(
                search, case=False, na=False
            )
        ]

    total = len(df)

    try:
        per = max(
            1,
            min(int(request.args.get("per_page", 10)), 100)
        )
        page = max(
            1,
            int(request.args.get("page", 1))
        )
    except ValueError:
        return jsonify({"error": "Invalid pagination parameters."}), 400

    df = df.iloc[(page - 1) * per:page * per]

    cols = [
        "id",
        "grade",
        "purpose",
        "state",
        "loan_amount",
        "interest_rate",
        "status"
    ]

    rows = []

    for _, r in df.iterrows():

        item = {}

        for col in cols:

            v = r.get(col)

            item[col] = (
                None
                if pd.isna(v)
                else (
                    float(v)
                    if col in ["loan_amount", "interest_rate"]
                    else str(v)
                )
            )

        rows.append(item)

    return jsonify({
        "rows": rows,
        "page": page,
        "pages": math.ceil(total / per),
        "total": total
    })


# --------------------------------------------------
# CSV UPLOAD API
# --------------------------------------------------

@app.post("/api/upload")
def upload():

    global DATA

    f1 = request.files.get("finance_1")
    f2 = request.files.get("finance_2")

    if not f1 or not f2:
        return jsonify({
            "error": "Please upload both finance_1 and finance_2 CSV files."
        }), 400

    if (
        not f1.filename.lower().endswith(".csv")
        or not f2.filename.lower().endswith(".csv")
    ):
        return jsonify({
            "error": "Only CSV files are accepted."
        }), 400

    # Secure filenames and save in Dataset folder.
    filename1 = secure_filename(f1.filename)
    filename2 = secure_filename(f2.filename)

    if not filename1 or not filename2:
        return jsonify({"error": "Invalid file name."}), 400

    p1 = DATA_DIR / "finance_1.csv"
    p2 = DATA_DIR / "finance_2.csv"

    try:

        f1.save(p1)
        f2.save(p2)

        prepared = load_and_prepare(p1, p2)

        # Save to MySQL before updating in-memory data.
        message = persist_mysql(prepared)

        DATA = prepared

        return jsonify({
            "message": (
                f"Successfully processed {len(DATA):,} loans. "
                f"{message}"
            ),
            "rows": len(DATA),
            "columns": len(DATA.columns)
        })

    except Exception as e:

        app.logger.exception("CSV upload failed")

        return jsonify({
            "error": str(e)
        }), 400


# --------------------------------------------------
# LOAD EXISTING DATA
# --------------------------------------------------

def load_existing():

    global DATA

    p1 = DATA_DIR / "finance_1.csv"
    p2 = DATA_DIR / "finance_2.csv"

    if p1.exists() and p2.exists():

        try:

            DATA = load_and_prepare(p1, p2)

            print(
                f"Loaded {len(DATA):,} loan records from Dataset/."
            )

        except Exception as e:

            print(f"Dataset not loaded: {e}")


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    load_existing()

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
