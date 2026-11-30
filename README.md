# 🏦 Bank Loan Analytics – Portfolio Intelligence

**A Data Analytics and Visualization System for Financial Loan Portfolio Management**

[![Python](https://img.shields.io/badge/Python-3.x-blue?logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-Backend-black?logo=flask)](https://flask.palletsprojects.com/)
[![MySQL](https://img.shields.io/badge/MySQL-Database-4479A1?logo=mysql&logoColor=white)](https://www.mysql.com/)
[![Pandas](https://img.shields.io/badge/Pandas-Data%20Analysis-150458?logo=pandas&logoColor=white)](https://pandas.pydata.org/)
[![JavaScript](https://img.shields.io/badge/JavaScript-Frontend-F7DF1E?logo=javascript&logoColor=black)](https://developer.mozilla.org/en-US/docs/Web/JavaScript)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## 📌 Overview

**Bank Loan Analytics – Portfolio Intelligence** is a web-based financial data analytics and visualization system designed to help banks and financial institutions monitor loan portfolios, analyze repayment performance, and identify potential credit risks.

The application processes loan datasets from CSV files, performs data cleaning and analysis using Python and Pandas, stores processed records in a MySQL database, and presents meaningful financial insights through an interactive dashboard.

The system transforms raw financial data into understandable information using KPIs, charts, tables, and loan risk analysis.

## 🎯 Project Objectives

- Analyze overall bank loan portfolio performance.
- Monitor loan applications and funded amounts.
- Track total payments and repayment performance.
- Identify fully paid, current, and charged-off loans.
- Analyze loan distribution by grade and purpose.
- Compare charged-off rates across loan categories.
- Provide interactive financial dashboards.
- Store processed loan information in MySQL.

## ✨ Key Features

### 1. 📊 Loan Portfolio Dashboard
- Total loan applications.
- Total funded amount.
- Total amount received.
- Average interest rate.
- Average Debt-to-Income (DTI) ratio.
- Loan status distribution.

### 2. ⚠️ Credit Risk Analysis
- Charged-off loan analysis.
- Loan grade comparison.
- Repayment performance analysis.
- Risk distribution by loan category.
- Identification of categories with higher observed charge-off rates.

### 3. 📋 Loan Management Table
- View individual loan records.
- Search by Loan ID.
- Filter by loan grade.
- Filter by loan status.
- Filter by loan purpose.
- Filter by state.
- View loan amount and interest rate.

### 4. 📈 Loan Breakdown Analysis
Analyze loan portfolios based on:
- Loan grade.
- Loan purpose.
- Home ownership.
- Verification status.
- Loan status.
- Geographic distribution.

### 5. 📂 CSV File Upload
The system accepts two CSV datasets:

- `finance_1.csv` – Contains loan details.
- `finance_2.csv` – Contains repayment information and loan status.

Both datasets are combined using the common Loan ID.

### 6. 🗄️ MySQL Database Integration
- Store processed loan records.
- Maintain persistent financial data.
- Retrieve records through backend APIs.
- Manage data using MySQL Workbench.

## 👨‍💻 Developer

**Kapil Thagunna**

B.Sc. CSIT Student | Computer Science Student | Data Analyst

- GitHub: [@kapil-th](https://github.com/kapil-th)
- Project Repository: https://github.com/kapil-th/Bank-Loan-Analysis.git

## 📄 License

This project is intended for educational and portfolio purposes.

---

**Built with Python, Flask, Pandas and MySQL.**
