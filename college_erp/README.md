# Enterprise College Management System (CMS / ERP)

A comprehensive, mainstream, self-hostable Enterprise College Management System built in **pure Python** with **local SQLite database** (`college_erp.db`), zero external daemon dependencies, integrated local **Ollama AI** with auto-reply and control panel, custom **deep learning / NLP automated exam evaluation**, **College Cloud (Campus Drive)**, **Webmail**, **Wi-Fi access policies**, and built-in pure-Python network protocol daemons (**DNS, RADIUS, LDAP, SMTP**).

---

## 🏛️ System Architecture & Highlights

- **Pure Python Codebase**: Built without downloading external server executables (e.g. BIND9, FreeRADIUS, OpenLDAP, Postfix). All network protocol daemons are written from scratch in standard Python standard library (`socket`, `socketserver`, `threading`).
- **Database**: 100% self-contained SQLite database with **168 relational tables** and strict foreign key integrity.
- **Local AI & NLP**:
  - **Local Ollama Integration** (`http://localhost:11434`): Auto-reply for helpdesk tickets, student assistance, and an interactive Control Panel.
  - **Resilient Fallback NLP Engine**: Deterministic intent extraction and keyword heuristics ensuring zero downtime even when Ollama is offline.
  - **Exam Evaluation DL/NLP Engine**: Cosine similarity via TF-IDF n-grams + token stemming concept matching + length penalty + optional Ollama rubric reasoning.
- **Campus Network Daemons (RFC Compliant)**:
  - **DNS Server (RFC 1035)** on UDP `5353` / `5354`: Real-time sinkhole blocking (`0.0.0.0`) for prohibited domains and query audit logging.
  - **RADIUS Server (RFC 2865/2866)** on UDP `18120` / `18121`: Authenticates against the ERP user database, enforcing bandwidth profiles and curfew hours (e.g. 06:00–23:00 for students).
  - **LDAP Server (RFC 4511)** on TCP `3890`: Custom ASN.1 BER reader/writer supporting simple bind and directory search (`dc=campus,dc=local`).
  - **SMTP Server (RFC 5321)** on TCP `2525`: Accepts MIME mail and stores messages directly into users' SQLite mailboxes.
- **Campus Apps**:
  - **College Cloud Drive**: Internal file storage with folder hierarchy, quotas, download/preview, and granular departmental/role-based file sharing.
  - **College Webmail**: In-browser client for `@campus.local` email routing.
- **Complete Institutional Modules**:
  - Admissions, Students, Academics, Faculty, Attendance, Examinations, Gradebook, Finance, Fee Collection, Payroll, Library, Hostel, Transport (with GPS tracking simulator), Infrastructure, Laboratories, Inventory, Placements, Research, Accreditation (NAAC/NBA), LMS, Security, and Digital ID Cards.

---

## 🚀 Quick Start

### 1. Requirements & Setup
Ensure Python 3.10+ is installed:
```bash
cd college_erp
python -m pip install -r requirements.txt
```

### 2. Initialize Database & Seed Institutional Data
```bash
# Initialize all 168 tables in SQLite
python run.py init-db

# Seed 35 users, campuses, courses, subjects, wifi policies, model exam answers, etc.
python run.py seed
```

### 3. Check System Status
```bash
python run.py status
```

### 4. Run the Full Application (Web + Daemons)
To launch the Flask web application along with background DNS, RADIUS, LDAP, and SMTP daemons:
```bash
python run.py run
```
Access the web portal at: `http://localhost:5000`

Or run specific components individually:
- **Web App Only**: `python run.py web`
- **Network Daemons Only**: `python run.py daemons`

---

## 🔑 Default Accounts (Password for all: `Password@123`)

| Role | Username | Primary Access / Capabilities |
| :--- | :--- | :--- |
| **Super Admin** | `admin` | Full ERP configuration, global controls |
| **IT SysAdmin** | `sysadmin` | Ollama Control Panel, DNS/RADIUS Wi-Fi Policies, Cloud Storage, Server Daemons |
| **Faculty / Evaluator** | `faculty_ml` | Exam Evaluator, Grading, Workload, LMS, Attendance, 24/7 Wi-Fi |
| **Student** | `aarav_sharma` | Student Portal, Webmail, Cloud Drive, Helpdesk Tickets, AI Chatbot |
| **Student (B.Tech)** | `diya_patel` | Student Portal, ID Card, Fee Payments, Library |
| **Hostel Warden** | `warden_bh1` | Hostel Allocations, Curfew Logs, Room Maintenance |
| **Finance Officer** | `finance_officer` | Invoices, Fee Receipts, Salary Payroll |

---

## 🌐 Network Protocol Services & Ports

| Daemon | Protocol | Default Port | Description |
| :--- | :--- | :--- | :--- |
| **Web ERP & UI** | HTTP / TCP | `5000` | Main institutional management interface |
| **DNS Server** | DNS / UDP | `5353` | Sinkholes blocked domains to `0.0.0.0` and logs queries |
| **RADIUS Auth** | RADIUS / UDP | `18120` | Authenticates Wi-Fi PAP credentials with curfew enforcement |
| **RADIUS Acct** | RADIUS / UDP | `18121` | Session accounting and bandwidth tracking |
| **LDAP Server** | LDAP / TCP | `3890` | Directory authentication (`uid=<username>,ou=users,dc=campus,dc=local`) |
| **SMTP Server** | SMTP / TCP | `2525` | Local email reception storing to SQLite inbox |
| **Ollama AI** | HTTP / TCP | `11434` | Local LLM host (optional; fallback engine handles offline mode) |

---

## 🤖 Ollama AI & Automated Exam Evaluator

### 1. Ollama AI Control Panel (`/admin/ollama/`)
- Configure model endpoint (default `http://localhost:11434`), temperature, top_p, and token quotas.
- Role-based rate limits (e.g., 20,000 daily tokens for students, 100,000 for faculty).
- Real-time telemetry, model ping, and live playground.
- Automatic ticket triage and resolution generation for helpdesk inquiries.

### 2. Local Deep Learning Exam Evaluator (`/exam-eval/`)
- Located in `app/core/exam_evaluator.py`.
- Evaluates student answers against official question paper model answer keys.
- **Metric Formulation**:
  $$\text{Score} = (\alpha \cdot \text{TF-IDF Cosine Similarity} + \beta \cdot \text{Keyword Stem Matching}) \times \text{Length Factor}$$
- Optional hybrid mode leverages local Ollama to evaluate reasoning and nuances against rubrics.

---

## 🧪 Running Automated Tests

Run the comprehensive end-to-end test suite:
```bash
python -m unittest tests.test_cms_core -v
```
All 9 test suites verify:
1. Database integrity & relational tables.
2. Ollama client and deterministic NLP fallback.
3. Deep Learning / NLP Exam Evaluator accuracy.
4. Pure-Python DNS server query resolution and sinkhole blocking.
5. RADIUS server PAP authentication, shared secret verification, and Wi-Fi curfew limits.
6. LDAP server ASN.1 BER encoding, simple bind, and search requests.
7. SMTP mail ingestion and SQLite Webmail inbox delivery.
8. College Cloud drive upload, quotas, and permission sharing.
9. Web application blueprints and routing.
