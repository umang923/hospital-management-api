# Hospital Management Backend API

A robust, enterprise-grade Hospital Management Backend API with hierarchy-based role permissions, built using **Python, Django, Django REST Framework (DRF), and JWT (SimpleJWT)**. It supports both **PostgreSQL** and **SQLite** out-of-the-box.

---

## 🏢 Role Hierarchy & Permissions Model

The application enforces a strict, hierarchical access control model as shown below:

```mermaid
graph TD
    SuperAdmin[Super Admin] --> HQs[Headquarters]
    HQs --> HQAdmin[HQ Admin]
    HQAdmin --> HQStaff[HQ Staff]
    HQAdmin --> SubHQs[Sub Headquarters]
    HQAdmin --> MR_HQ[Medical Representative - HQ Level]
    SubHQs --> SubHQStaff[Sub HQ Staff]
    SubHQs --> MR_SubHQ[Medical Representative - SubHQ Level]
```

### Roles & Access Rights
1. **Super Admin**: Global scope. Manage all Headquarters (HQs), Sub Headquarters (SubHQs), users, reports, and global dashboard metrics.
2. **HQ Admin**: Headquarters scope. Manage HQ Staff, Sub HQs under their own HQ, and all users (HQ Staff, Sub HQ Staff, MRs) assigned to their HQ or its sub-HQs.
3. **HQ Staff**: Headquarters scope. Manage Doctors, Visits, and Reports for their own HQ.
4. **Sub HQ Staff**: Sub-Headquarters scope. Manage Doctors and daily Visit reports for their assigned Sub HQ.
5. **Medical Representative (MR)**: Individual scope. View assigned doctors, mark visits, and submit daily reports.

---

## 🛠️ Tech Stack & Features
- **Backend Framework**: Django & Django REST Framework (DRF)
- **Authentication**: Stateless JWT Authentication (Access/Refresh Tokens)
- **Database**: PostgreSQL (fallback to SQLite via environment variable)
- **Query Utilities**: Search, Pagination, Range Filtering, and Ordering
- **Analytics Views**:
  - **Dashboard API**: Real-time counters scoped to user's hierarchy level (Total HQs, Sub HQs, Doctors, MRs, and Visit statuses).
  - **Reports API**: Searchable, sortable, and filterable visit logs with summaries.

---

## 🚀 Quick Start Instructions

### 1. Prerequisites
- Python 3.12+
- Git

### 2. Setup Virtual Environment & Install Dependencies
Clone or open the project folder in your terminal, and run:
```bash
# Create a virtual environment
python -m venv .venv

# Activate virtual environment
# On Windows (PowerShell):
.venv\Scripts\Activate.ps1
# On macOS/Linux:
source .venv/bin/activate

# Install requirements
pip install -r requirements.txt
```

### 3. Environment Variables Settings
Copy the example environment file:
```bash
cp .env.example .env
```
Open `.env` in your editor. By default, leaving `DATABASE_URL` empty configures the project to use a local **SQLite** database, requiring zero setup. To use **PostgreSQL**, supply your connection URL:
```env
DATABASE_URL=postgres://your_user:your_password@localhost:5432/your_db_name
```

### 4. Database Migrations
Create and apply database tables:
```bash
python manage.py migrate
```

### 5. Seed Demo Data (Highly Recommended!)
Seed the database with sample locations, doctors, visits, and users for all roles:
```bash
python manage.py seed_data
```

This will output the following test accounts (password for all accounts is **`password123`**):
* **Super Admin**: `superadmin`
* **HQ Admin (North)**: `hq_admin_north`
* **HQ Admin (South)**: `hq_admin_south`
* **HQ Staff (North)**: `hq_staff_north`
* **Sub HQ Staff (Noida)**: `subhq_staff_noida`
* **MR (Noida)**: `mr_noida`
* **MR (Gurgaon)**: `mr_gurgaon`
* **MR (Mysore)**: `mr_mysore`

### 6. Run Server
Start the development server:
```bash
python manage.py runserver
```
The server will start at: `http://127.0.0.1:8000/`

---

## 🧪 Running Unit Tests
The project features a comprehensive test suite covering RBAC permissions, JWT login flows, hierarchical query filtering, dashboard metrics, and reports:
```bash
python manage.py test
```

---

## 📬 Postman Collection Integration

We have supplied a complete Postman Collection file in the root directory:
📂 **[`postman_collection.json`](file:///d:/Hospital%20Management/postman_collection.json)**

### How to use:
1. Import `postman_collection.json` into Postman.
2. The collection defines two variables:
   - `baseUrl` (defaults to `http://127.0.0.1:8000`)
   - `authToken` (the JWT access token)
3. Execute the **Auth > Login** request with a test account (e.g., `superadmin` / `password123`).
4. Copy the returned `access` token.
5. Edit the collection variables in Postman and paste the access token in the `authToken` value.
6. Now you can hit all list, retrieve, dashboard, and report endpoints securely.
