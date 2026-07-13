# Clinic Automation System

A professional Django-based clinic management project for placement portfolio and LinkedIn showcase. It supports doctor and reception workflows, patient registration, appointment queue management, automated billing, prescription history, PDF reports, invoices, CSV export, and analytics dashboards.

## Key Features

- Doctor and reception role dashboards
- Patient directory with search and CSV export
- New patient registration
- Appointment booking with auto-generated appointment ID support
- Auto billing: Rs.800 for first visit and Rs.500 for follow-up
- Today's appointment queue with pending/completed/cancelled status
- Doctor prescription module with patient history
- PDF patient report generation
- PDF payment invoice generation
- Payment search and revenue overview
- Weekly, monthly and yearly income reports with charts
- Django admin configuration for all core records
- Portable default SQLite setup with optional SQL Server support

## Tech Stack

- Python
- Django
- SQLite by default
- Optional SQL Server via environment variables
- Bootstrap
- Chart.js
- ReportLab

## Setup

```bash
python -m venv env
env\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open: http://127.0.0.1:8000/

## Demo Users

Create two staff users from Django admin or shell:

- `doctor`
- `reception`

The app routes `doctor` to the doctor dashboard and `reception` to the reception dashboard after login.

## Optional SQL Server

By default the app uses SQLite. To use SQL Server, set these environment variables:

```bash
set DB_ENGINE=mssql
set DB_NAME=Clinic
set DB_HOST=.\SQLEXPRESS
set DB_DRIVER=ODBC Driver 17 for SQL Server
```

## Portfolio Highlights

This project demonstrates authentication, dashboard design, CRUD operations, search/filtering, PDF generation, CSV export, analytics, Django admin customization, and production-friendly configuration.
