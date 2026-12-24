# BankInsight — Banking Data Analytics and Reporting System

A beginner-friendly college project built with Python Flask, SQLite, HTML and CSS.

## Features
- Admin login
- Dashboard with customer, balance and transaction summaries
- Add and search customers
- Record deposits and withdrawals
- Prevent withdrawals that exceed the available balance
- Transaction history
- Analytics and reports
- Local SQLite database with sample customers

## Requirements
- Python 3.10 or newer
- Internet connection for the first Flask installation

## Run on Windows 10/11
1. Extract `BankInsight_Complete.zip`.
2. Open the extracted `BankInsight_Complete` folder.
3. Click the File Explorer address bar, type `cmd`, and press Enter.
4. Run these commands one at a time:

```cmd
py -m venv .venv
.venv\\Scripts\\activate
py -m pip install -r requirements.txt
py app.py
```

5. Open Chrome and visit `http://127.0.0.1:5000`.

## Demo login
- Username: `admin`
- Password: `admin123`

## Stop the server
Press `Ctrl + C` in the Command Prompt window.

## Database
The app automatically creates `bankinsight.db` in the project folder on first run and inserts three sample customers.

## Important
This is an educational demonstration only. Do not use real customer data, real banking credentials, or real financial transactions. Change the demo secret key and add proper authentication/security before any public deployment.
