# Aurelia Grand Hotel — Hotel Management System (HMS)

A single-hotel Management System built with **Python 3.12+ / Django 5.2 LTS** and **MySQL/MariaDB** (with SQLite support for local evaluation), following the **HMS Software Requirements Specification v3.1**.

## Features
- **Public & Guest Portal**: Home (hero slider & availability bar), About, Rooms & Suites, 6-photo Room Gallery with Lightbox, Contact with map, Availability Search (filters, sorting, nearest available dates), Atomic Booking (`transaction.atomic` + `select_for_update`), Price Breakdown (EGP, Service %, Tax %), My Reservations, and BR-7 Cancellation Fee preview.
- **Front Desk (Receptionist)**: Dashboard (today's arrivals, departures, in-house, available rooms), Walk-in Booking (no account needed), Reservation Search, Check-in (BR-10 date/ID check), Extra Charges, Printable Invoice, Cash / Simulated Card Payments (no card/CVV stored), and Check-out (BR-11 zero-balance enforcement).
- **Administration (Admin)**: Executive Dashboard, Daily Revenue Report with Chart.js, Room Types & Rooms Management (deactivation instead of physical delete), Staff Management, and Hotel Settings.

## Installation & Setup

1. **Create & activate virtual environment**
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .\.venv\Scripts\Activate.ps1
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**
   Copy `.env.example` to `.env` and update your MySQL/MariaDB credentials (or set `DB_ENGINE=sqlite3` for instant local testing):
   ```bash
   copy .env.example .env
   ```

4. **Apply migrations & seed sample data**
   ```bash
   python manage.py migrate
   python manage.py seed_data
   ```

5. **Run tests & development server**
   ```bash
   python manage.py test
   python manage.py runserver
   ```

## Default Seeded Accounts
| Role | Email | Password |
| :--- | :--- | :--- |
| **Admin** | `admin@hms.com` | `Admin1234` |
| **Receptionist** | `reception@hms.com` | `Recep1234` |
| **Guest 1** | `guest1@hms.com` | `Guest1234` |
| **Guest 2** | `guest2@hms.com` | `Guest1234` |
