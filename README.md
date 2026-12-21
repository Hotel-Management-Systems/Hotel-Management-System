<div align="center">

<img src="Implementation/Pictures/logo.png" alt="Aurelia Grand Hotel logo" width="200">

# 🏨 Hotel Management System

### Aurelia Grand Hotel

*One system for booking, front desk, billing and administration*

![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-5.2%20LTS-092E20?style=for-the-badge&logo=django&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-MariaDB-4479A1?style=for-the-badge&logo=mysql&logoColor=white)
![SRS](https://img.shields.io/badge/SRS-v3.1%20Final-C9A227?style=for-the-badge)

**[📘 Requirements](Software%20Requirement%20Specification/Readme.md)** &nbsp;•&nbsp; **[💻 Implementation](Implementation/Readme.md)** &nbsp;•&nbsp; **[🚀 Quick Start](#-quick-start)** &nbsp;•&nbsp; **[👥 Team](#-team)**

</div>

---

## ✨ About

A web application for a **single hotel branch**. Guests search and book rooms, receptionists handle check-in, check-out and payments, and administrators manage rooms, staff and revenue.

## 🔄 Reservation Lifecycle

```mermaid
flowchart LR
    A([Search]) --> B[Confirmed]
    B --> C[Checked-in]
    C --> D([Checked-out])
    B --> E([Cancelled])
```

## 🧭 Explore the Project

### 📘 Analysis & Design

| Document | Link |
| :--- | :--- |
| SRS overview | [Open](Software%20Requirement%20Specification/Readme.md) |
| SRS v3.1 (Final) | [Read PDF](Software%20Requirement%20Specification/Hotel_Management_System_SRS_v3_1%20final.pdf) |
| SRS v2.0 | [Read PDF](Software%20Requirement%20Specification/Hotel%20Management%20System%20SRS%20v2.0.pdf) |
| Diagrams | [Use Case](Software%20Requirement%20Specification/Diagrams/Use%20Case%20Diagram.png) · [Activity](Software%20Requirement%20Specification/Diagrams/Activity%20Diagram.png) · [Class](Software%20Requirement%20Specification/Diagrams/Class%20Diagram.drawio.png) · [ER](Software%20Requirement%20Specification/Diagrams/ER%20Diagram.drawio.png) · [State](Software%20Requirement%20Specification/Diagrams/State%20Diagram.drawio.png) · [Architecture](Software%20Requirement%20Specification/Diagrams/Architecture%20Diagram.png) |
| Sequence diagrams | [Login](Software%20Requirement%20Specification/Diagrams/Sequence%20Diagram%201.png) · [Make Reservation](Software%20Requirement%20Specification/Diagrams/Sequence%20Diagram%202.png) · [Cancel Reservation](Software%20Requirement%20Specification/Diagrams/Sequence%20Diagram%203.png) · [Check-in](Software%20Requirement%20Specification/Diagrams/Sequence%20Diagram%204.png) · [Check-out & Payment](Software%20Requirement%20Specification/Diagrams/Sequence%20Diagram%205.png) |

### 💻 Source Code

| Module | What is inside |
| :--- | :--- |
| [Implementation guide](Implementation/Readme.md) | Full setup and usage |
| [Accounts](Implementation/HMS/accounts) | Registration, login, roles, staff |
| [Rooms](Implementation/HMS/rooms) | Public pages, room types, rooms, settings |
| [Reservations](Implementation/HMS/reservations) | Search, booking, cancellation, front desk |
| [Billing](Implementation/HMS/billing) | Charges, invoices, payments, revenue report |
| [Settings](Implementation/HMS/HMS/settings.py) | Project configuration |
| [Templates](Implementation/HMS/templates) · [Static files](Implementation/HMS/static) | Interface |
| [Tests](Implementation/HMS/reservations/tests.py) | Reservation tests |
| [Pictures](Implementation/Pictures) | Project pictures |

## 🚀 Quick Start

```bash
git clone https://github.com/Hotel-Management-Systems/Hotel-Management-System.git
cd Hotel-Management-System/Implementation/HMS
```

Then follow the [setup steps](Implementation/Readme.md#getting-started) in the implementation guide.

## 👥 Team

| Name | Department |
| :--- | :--- |
| مصطفى محمد محمد ابراهيم | Network Technology |
| أحمد طارق محمد حسين | Network Technology |
| محمد جمال محمد صادق | Network Technology |
| عمر عادل أحمد | Information Systems |
| محمد صبري جمعة | Information Systems |
| محمود محمد فوزي | Computer Science |
| عبدالله عمر ابراهيم | Information Systems |

**Supervision:** Dr. Nagwa Yaseen 
· Eng. Moataz Ibrahim

---

<div align="center">

**October 6 University** · Faculty of Information Systems and Computer Science<br>
Web App Development Project

</div>
