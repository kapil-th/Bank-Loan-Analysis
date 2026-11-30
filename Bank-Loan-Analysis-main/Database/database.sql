-- Bank Loan Analytics database
-- Run this script in MySQL Workbench before starting the Flask application.

CREATE DATABASE IF NOT EXISTS bank_loan_analytics
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE bank_loan_analytics;

-- The Flask app stores the consolidated, dashboard-ready records here.
-- The source CSVs remain in Dataset/ and are processed by Pandas.
CREATE TABLE IF NOT EXISTS loan_analytics (
    id VARCHAR(80) NOT NULL,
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
    issue_date VARCHAR(40),
    PRIMARY KEY (id),
    INDEX idx_grade (grade),
    INDEX idx_status (status),
    INDEX idx_purpose (purpose),
    INDEX idx_state (state)
);

-- Optional checks after importing through the web application:
SELECT COUNT(*) AS total_loans FROM loan_analytics;

SELECT status, COUNT(*) AS loan_count,
       SUM(funded_amount) AS funded_amount,
       SUM(total_payment) AS amount_received
FROM loan_analytics
GROUP BY status
ORDER BY loan_count DESC;

SELECT grade,
       COUNT(*) AS loan_count,
       SUM(CASE WHEN LOWER(status) = 'charged off' THEN 1 ELSE 0 END) AS charged_off_loans,
       ROUND(
         100.0 * SUM(CASE WHEN LOWER(status) = 'charged off' THEN 1 ELSE 0 END)
         / NULLIF(COUNT(*), 0), 2
       ) AS charged_off_rate_pct,
       SUM(CASE WHEN LOWER(status) = 'charged off' THEN funded_amount ELSE 0 END) AS charged_off_funded_amount
FROM loan_analytics
GROUP BY grade
ORDER BY grade;

SELECT purpose, COUNT(*) AS loan_count, SUM(funded_amount) AS funded_amount
FROM loan_analytics
GROUP BY purpose
ORDER BY funded_amount DESC;
