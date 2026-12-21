<div align="center">

<img src="Pictures/logo.png" alt="Aurelia Grand Hotel logo" width="160">

# Aurelia Grand Hotel: Hotel Management System

Implementation of the Hotel Management System web application

**Python 3.12+** · **Django 5.2 LTS** · **MySQL / MariaDB** · **SQLite**

<img src="Pictures/Hero%201.png" alt="Aurelia Grand Hotel" width="100%">

</div>

## Contents

- [Overview](#overview)
- [Features](#features)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Demo Accounts](#demo-accounts)
- [Main Pages](#main-pages)
- [Testing](#testing)
- [Gallery](#gallery)
- [Documentation](#documentation)

## Overview

A management system for a single hotel, built from the [Software Requirements Specification v3.1](../Software%20Requirement%20Specification/Hotel_Management_System_SRS_v3_1%20final.pdf). It serves guests, receptionists and administrators.

## Features

| Portal | What it does |
| :--- | :--- |
| **Public & Guest** | Home, About, Rooms & Suites, room gallery, Contact, availability search, atomic booking, price breakdown, My Reservations, cancellation fee preview |
| **Front Desk** | Daily dashboard, walk-in booking, reservation search, check-in, extra charges, invoices, cash and simulated card payments, check-out |
| **Administration** | Dashboard, revenue report, room types and rooms management, staff management, hotel settings |

## Project Structure

| Path | Contents |
| :--- | :--- |
| [`HMS/`](HMS/) | The Django project |
| [`HMS/HMS/`](HMS/HMS/) | [Settings](HMS/HMS/settings.py) and [root URLs](HMS/HMS/urls.py) |
| [`HMS/accounts/`](HMS/accounts/) | Users, roles, login, registration, staff |
| [`HMS/rooms/`](HMS/rooms/) | Public pages, room types, rooms, hotel settings |
| [`HMS/reservations/`](HMS/reservations/) | Search, booking, cancellation, check-in and check-out |
| [`HMS/billing/`](HMS/billing/) | Extra charges, invoices, payments, revenue report |
| [`HMS/templates/`](HMS/templates/) | Shared layout and error pages |
| [`HMS/static/`](HMS/static/) | CSS, JavaScript and images used by the site |
| [`HMS/media/`](HMS/media/) | Uploaded files |
| [`Pictures/`](Pictures/) | Original project pictures |

## Getting Started

You need [Python 3.12+](https://www.python.org/downloads/) and Git. MySQL is optional.

```bash
git clone https://github.com/Hotel-Management-Systems/Hotel-Management-System.git
cd Hotel-Management-System/Implementation/HMS

python -m venv .venv
source .venv/Scripts/activate      # Git Bash on Windows
# .\.venv\Scripts\Activate.ps1     # PowerShell
# source .venv/bin/activate        # Linux / macOS

pip install -r requirements.txt
cp .env.example .env
```

Open `.env` and choose a database:

- **SQLite (quickest):** set `DB_ENGINE=sqlite3`
- **MySQL / MariaDB:** create a database named `hms_db`, keep `DB_ENGINE=mysql` and fill in your credentials

Then run:

```bash
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

Open <http://127.0.0.1:8000/>.

## Demo Accounts

Created by [`seed_data`](HMS/rooms/management/commands/seed_data.py). For local testing only.

| Role | Email | Password |
| :--- | :--- | :--- |
| Admin | `admin@hms.com` | `Admin1234` |
| Receptionist | `reception@hms.com` | `Recep1234` |
| Guest | `guest1@hms.com` | `Guest1234` |
| Guest | `guest2@hms.com` | `Guest1234` |

## Main Pages

| Page | Path |
| :--- | :--- |
| Home | `/` |
| Rooms & Suites | `/rooms/` |
| Availability search | `/reservations/search/` |
| Login | `/accounts/login/` |
| Register | `/accounts/register/` |
| My reservations | `/reservations/my/` |
| Front desk | `/reservations/frontdesk/` |
| Admin dashboard | `/reservations/admin-dashboard/` |
| Revenue report | `/billing/reports/revenue/` |

## Testing

```bash
python manage.py test reservations.tests
```

The tests are in [`reservations/tests.py`](HMS/reservations/tests.py).

## Gallery

### Rooms

| Single | Double | Suite |
| :---: | :---: | :---: |
| <img src="Pictures/single-1.png" alt="Single room" width="280"> | <img src="Pictures/double-1.png" alt="Double room" width="280"> | <img src="Pictures/Suite-1.jpg" alt="Suite" width="280"> |

### Facilities

| Dining | Pool |
| :---: | :---: |
| <img src="Pictures/Dining.png" alt="Dining" width="420"> | <img src="Pictures/Pool.png" alt="Pool" width="420"> |
| **Spa** | **Concierge** |
| <img src="Pictures/Spa.png" alt="Spa" width="420"> | <img src="Pictures/concierge.png" alt="Concierge" width="420"> |

[See all pictures](Pictures/)

## Documentation

- [SRS v3.1 (final)](../Software%20Requirement%20Specification/Hotel_Management_System_SRS_v3_1%20final.pdf)
- [SRS v2.0](../Software%20Requirement%20Specification/Hotel%20Management%20System%20SRS%20v2.0.pdf)
- Diagrams: [Use Case](../Software%20Requirement%20Specification/Diagrams/Use%20Case%20Diagram.png) · [Class](../Software%20Requirement%20Specification/Diagrams/Class%20Diagram.drawio.png) · [ER](../Software%20Requirement%20Specification/Diagrams/ER%20Diagram.drawio.png) · [Activity](../Software%20Requirement%20Specification/Diagrams/Activity%20Diagram.png) · [State](../Software%20Requirement%20Specification/Diagrams/State%20Diagram.drawio.png) · [Architecture](../Software%20Requirement%20Specification/Diagrams/Architecture%20Diagram.png)
- Sequence diagrams: [1](../Software%20Requirement%20Specification/Diagrams/Sequence%20Diagram%201.png) · [2](../Software%20Requirement%20Specification/Diagrams/Sequence%20Diagram%202.png) · [3](../Software%20Requirement%20Specification/Diagrams/Sequence%20Diagram%203.png) · [4](../Software%20Requirement%20Specification/Diagrams/Sequence%20Diagram%204.png) · [5](../Software%20Requirement%20Specification/Diagrams/Sequence%20Diagram%205.png)
