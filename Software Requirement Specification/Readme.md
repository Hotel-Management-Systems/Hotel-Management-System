<div align="center">

<img src="../Implementation/Pictures/logo.png" alt="Aurelia Grand Hotel logo" width="200">

# 🏨 Aurelia Grand Hotel

### Hotel Management System (HMS) — Software Requirements Specification

**Web App Development Project** · October 6 University · Faculty of Information Systems and Computer Science

</div>

---

This folder contains the full **Software Requirements Specification (SRS)** of the Hotel Management System: a web application that lets a hotel manage rooms, reservations, guests, billing and a revenue report through a browser. The document follows the **IEEE Std 830-1998** structure and the Web Engineering activities of the course (communication, planning, modeling, construction, deployment).

![Version](https://img.shields.io/badge/SRS-v3.1%20Final-blue)
![Requirements](https://img.shields.io/badge/Functional%20Requirements-38-green)
![Use Cases](https://img.shields.io/badge/Use%20Cases-16-orange)
![Stack](https://img.shields.io/badge/Stack-Django%20%7C%20MySQL%20%7C%20HTML%2FCSS%2FJS-purple)

---

## 📑 Table of Contents

1. [Documents](#-documents)
2. [Project at a Glance](#-project-at-a-glance)
3. [Scope](#-scope)
4. [User Classes](#-user-classes)
5. [System Modules](#-system-modules)
6. [Key Business Rules](#-key-business-rules)
7. [Technology Stack](#-technology-stack)
8. [Diagrams](#-diagrams)
9. [Incremental Delivery Plan](#-incremental-delivery-plan)
10. [Repository Structure](#-repository-structure)
11. [Version History](#-version-history)
12. [Team](#-team)

---

## 📄 Documents

| Document | Description |
|---|---|
| [**SRS v3.1 (Final)**](Hotel_Management_System_SRS_v3_1%20final.pdf) | Final version after supervisor review. Adds Assumptions (A-1 to A-11), Limitations (L-1 to L-14) and Constraints (C-1 to C-9). **Use this one.** |
| [SRS v2.0](Hotel%20Management%20System%20SRS%20v2.0.pdf) | Complete revision fitted to a 3-week implementation. Kept for history. |
| [Diagrams folder](Diagrams/) | All UML and design diagrams used in the SRS (PNG). |

---

## 🎯 Project at a Glance

| Item | Count |
|---|---|
| Functional Requirements | **38** (in 7 modules) |
| Non-Functional Requirements | **28** |
| Business Rules | **14** (BR-12 deferred) |
| Use Cases | **16** |
| Test Cases | **20** |
| Risks | **12** |
| Assumptions / Constraints / Limitations | **11 / 9 / 14** |
| Weekly Increments | **3** |
| Data Entities | **10** |

---

## 🧭 Scope

The HMS is a client/server web application for **one hotel branch**.

| ✅ Inside the Scope | ❌ Outside the Scope |
|---|---|
| Public pages: Home, About, Rooms, Contact | Real online payment gateway (payment is recorded by staff; simulated page in the demo) |
| Registration, login, logout, 4 access levels | Native mobile app (the site is responsive) |
| Admin: room types, rooms, staff accounts, settings | E-mail and SMS notifications |
| Availability search with filters | Restaurant, spa, housekeeping, inventory, payroll |
| Online reservation and cancellation (with cancellation fee rule) | Multi-branch hotel chains and channel managers |
| Walk-in booking at the front desk | Features deferred to a later version (SRS Section 11.2) |
| Check-in, check-out and extra charges | |
| Invoices with tax and service charge, partial payments, browser print | |
| Receptionist and Admin dashboards, revenue report | |

---

## 👥 User Classes

| Role | Description |
|---|---|
| **Visitor** | Anyone without an account. Browses hotel info, rooms and availability. Cannot book. |
| **Guest** | Registered customer. Books and cancels their own reservations. |
| **Receptionist** | Front desk employee. Walk-in bookings, check-in/out, extra charges, invoices, payments. Cannot change rooms, prices or staff. |
| **Admin (Manager)** | Full access: rooms, room types, staff, settings, revenue report. |

---

## 🧩 System Modules

| Module | Main Functions |
|---|---|
| **Public Information** | Hotel pages, room types with photo and prices |
| **Accounts and Access** | Registration, login, roles (RBAC), staff accounts |
| **Room Management** | Room types, rooms, room status |
| **Search and Reservation** | Availability search, booking, cancellation, walk-in booking |
| **Front Desk** | Check-in, check-out, extra charges, dashboard |
| **Billing and Payment** | Invoices, tax, payments, printing |
| **Reports and Administration** | Revenue report, dashboards, settings |

---

## 📏 Key Business Rules

| Rule | Summary |
|---|---|
| **BR-1** | Stay length: minimum 1 night, maximum 30 nights. |
| **BR-2** | Check-in 2:00 PM, check-out 12:00 PM. Late check-out is an extra charge. |
| **BR-3** | A room cannot have two active reservations with overlapping nights (no double booking). |
| **BR-5** | Number of guests cannot exceed the room type capacity. |
| **BR-6** | Allowed status paths only: `Confirmed → Checked-in → Checked-out` and `Confirmed → Cancelled`. |
| **BR-7** | Free cancellation until 24 hours before 2:00 PM of the check-in date; later cancellation is charged one night. |
| **BR-8** | Price per night is copied into the reservation when created (price snapshot). |
| **BR-9** | `Subtotal = nights × price + extras`, `Service = % of subtotal`, `Tax = % of (subtotal + service)`, `Total = subtotal + service + tax`. |
| **BR-11** | Check-out only when the invoice balance is zero. |
| **BR-13** | Users, rooms, reservations, invoices and payments are never physically deleted. |

Example (TC-12): 3 nights × 1,000 EGP, service 12%, tax 14% → Subtotal **3,000.00** · Service **360.00** · Tax **470.40** · Total **3,830.40** EGP.

---

## 🛠 Technology Stack

| Layer | Technology |
|---|---|
| **Client** | HTML5, CSS3 (Flexbox/Grid), JavaScript — responsive from 360 px |
| **Server** | Python 3.12, Django 5.2 LTS |
| **Database** | MySQL 8.x / MariaDB (InnoDB, transactions and row locks) |
| **Security** | Django PBKDF2 password hashing, Django ORM (parameterized queries), CSRF tokens, HttpOnly sessions, RBAC, OWASP Top 10 checklist |
| **Tools** | Git, XAMPP (MariaDB), phpMyAdmin |

---

## 🖼 Diagrams

Click any link to open the diagram image.

| # | Diagram | SRS Figure | Link |
|---|---|---|---|
| 1 | Use Case Diagram | Fig. 7.1 | [Open](Diagrams/Use%20Case%20Diagram.png) |
| 2 | Activity Diagram — Make Reservation | Fig. 7.2 | [Open](Diagrams/Activity%20Diagram.png) |
| 3 | Sequence Diagram — Login | Fig. 7.3 | [Open](Diagrams/Sequence%20Diagram%201.png) |
| 4 | Sequence Diagram — Make Reservation | Fig. 7.4 | [Open](Diagrams/Sequence%20Diagram%202.png) |
| 5 | Sequence Diagram — Cancel Reservation | Fig. 7.5 | [Open](Diagrams/Sequence%20Diagram%203.png) |
| 6 | Sequence Diagram — Check-in | Fig. 7.6 | [Open](Diagrams/Sequence%20Diagram%204.png) |
| 7 | Sequence Diagram — Check-out, Billing and Payment | Fig. 7.7 | [Open](Diagrams/Sequence%20Diagram%205.png) |
| 8 | Technical Architecture | Fig. 9.1 | [Open](Diagrams/Architecture%20Diagram.png) |
| 9 | Class Diagram | Fig. 9.2 | [Open](Diagrams/Class%20Diagram.drawio.png) |
| 10 | Entity-Relationship (ER) Diagram | Fig. 9.3 | [Open](Diagrams/ER%20Diagram.drawio.png) |
| 11 | State Diagram (Reservation, Room, Invoice, Account) | Section 9.5 | [Open](Diagrams/State%20Diagram.drawio.png) |

---

## 🗓 Incremental Delivery Plan

The system is built in **3 weekly increments**. Each increment repeats communication, planning, modeling, construction and deployment, and delivers a working part.

| Increment | Use Cases | Delivered Result |
|---|---|---|
| **Week 1 — Foundation** | UC1, UC2, UC4, UC5, UC14, UC15, UC23 | Database script, template and style guide; public pages, registration, login, roles, staff accounts, rooms and room types, settings |
| **Week 2 — Reservations** | UC7, UC8, UC9, UC10 | Availability search, online booking, My Reservations with cancellation, walk-in booking |
| **Week 3 — Front desk, billing and finish** | UC11, UC18, UC12, UC13, UC16 | Check-in/out, extra charges, invoices, payments, revenue report, dashboards, regression test, README, demo |

Work is split into three parallel tracks every week: **(A)** accounts, rooms and admin screens · **(B)** search and reservations · **(C)** front desk, billing and reports.

---

## 📂 Repository Structure

```text
Hotel-Management-System/
├── Implementation/
│   ├── HMS/
│   ├── Pictures/
│   └── Readme.md
├── README.md
└── Software Requirement Specification/
    ├── Diagrams/
    │   ├── Activity Diagram.png
    │   ├── Architecture Diagram.png
    │   ├── Class Diagram.drawio.png
    │   ├── ER Diagram.drawio.png
    │   ├── Sequence Diagram 1.png        (Login)
    │   ├── Sequence Diagram 2.png        (Make Reservation)
    │   ├── Sequence Diagram 3.png        (Cancel Reservation)
    │   ├── Sequence Diagram 4.png        (Check-in)
    │   ├── Sequence Diagram 5.png        (Check-out)
    │   ├── State Diagram.drawio.png
    │   └── Use Case Diagram.png
    ├── Hotel Management System SRS v2.0.pdf
    ├── Hotel_Management_System_SRS_v3_1 final.pdf
    └── Readme.md
```

---

## 🕘 Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | — | First submission SRS for the first project discussion. |
| 2.0 | 2026-12-07 | Complete revision fitted to a 3-week implementation: 38 functional requirements, business rules BR-1 to BR-14, measurable non-functional requirements, external interfaces, 16 use cases, corrected data model, test plan and risks. |
| 3.0 | 2026-12-10 | Final version after supervisor review. Added Assumptions (A-1 to A-11), Limitations (L-1 to L-14) and Constraints (C-1 to C-9). Business Rules moved to Section 2.7 (rules unchanged). |
| 3.1 | 2026-12-10 | Backend changed from PHP to Python 3.12 with Django 5.2 LTS (MySQL/MariaDB kept). Updated the related constraints, assumptions, non-functional requirements, sections and Figure 9.1. |

---

## 👨‍💻 Team

| Name | ID | Department | Section |
|---|---|---|---|
| مصطفى محمد محمد ابراهيم | 24300047 | Network Technology | C9 |
| أحمد طارق محمد حسين | 24300084 | Network Technology | C9 |
| محمد جمال محمد صادق | 24300037 | Network Technology | C9 |
| عمر عادل أحمد | 23011622 | Information Systems | C7 |
| محمد صبري جمعة | 23017524 | Information Systems | C7 |
| محمود محمد فوزي | 24300014 | Computer Science | C3 |
| عبدالله عمر ابراهيم | 202203920 | Information Systems | C6 |

**Under the supervision of:** Dr. Nagwa Yaseen · Eng. Moataz Ibrahim

---

<p align="center"><sub>October 6 University · Faculty of Information Systems and Computer Science · Web App Development Project</sub></p>
