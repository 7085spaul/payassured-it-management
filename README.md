# PayAssured Technology Management

A small internal application for employee records, equipment assignments, software renewals and recurring technology expenses.

## What’s included

- **Dashboard** with 12 metrics, category charts, upcoming renewals and upcoming hardware warranties.
- **Employees** with searchable department filters, unique employee IDs and email addresses, updates and a view of assigned assets.
- **IT assets** with creation, detail, status, notes, search, filters, sorting, assignment and unassignment.
- **Subscriptions** with creation, detail, search, filters, calendar renewals, auto-renewal settings and license utilization.
- **MySQL schema and fictional sample data** with 5 employees, 10 assets and 8 subscriptions.

## Stack and structure

| Path | Purpose |
| --- | --- |
| `frontend/` | Node.js HTTP server and responsive HTML, CSS and JavaScript |
| `backend/` | Python Flask REST API, input validation and dashboard calculations |
| `db/` | MySQL 8 schema and seed |
| `tests/` | Business logic and API validation tests |
| `screenshots/` | Destination for the five required browser screenshots |
| `.env.example` | Local configuration template |

## Run locally

Install Python 3.11+, Node.js 22+, and MySQL 8.0.16+ with its command-line client. Start MySQL. All commands start from the repository root.

1. As a MySQL administrator, create a local database and development account. Replace the example password with your own value.

   ```sql
   CREATE DATABASE payassured CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_as_ci;
   CREATE USER 'payassured'@'127.0.0.1' IDENTIFIED BY 'replace-this-password';
   GRANT ALL PRIVILEGES ON payassured.* TO 'payassured'@'127.0.0.1';
   ```

2. Run `mysql --host=127.0.0.1 --user=payassured -p payassured` from the project root, then enter these commands in the MySQL prompt.

   ```sql
   SOURCE db/schema.sql;
   SOURCE db/seed.sql;
   ```

   The seed uses fictional records and dates relative to the current IST date. Seed once for a clean demo. Running the seed again preserves existing matching records.

3. Copy `.env.example` to `.env` and set your database connection. The file is ignored by Git.

   | Variable | Purpose | Default |
   | --- | --- | --- |
   | `DB_HOST` | MySQL host | `127.0.0.1` |
   | `DB_PORT` | MySQL port | `3306` |
   | `DB_USER` | MySQL user | `payassured` |
   | `DB_PASSWORD` | MySQL password | Empty |
   | `DB_NAME` | MySQL database | `payassured` |
   | `CORS_ORIGINS` | Comma-separated frontend origins | `http://localhost:5173,http://127.0.0.1:5173` |
   | `API_URL` | API URL used by the browser | `http://127.0.0.1:8000` |
   | `FRONTEND_PORT` | Node frontend port | `5173` |

4. Set up Python and start the API on Windows PowerShell.

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r backend/requirements.txt
   .\.venv\Scripts\python.exe -m flask --app backend.main run --port 8000
   ```

   On macOS or Linux, replace `.\.venv\Scripts\python.exe` with `.venv/bin/python`.

5. Start the frontend in a second terminal. It has no npm package dependencies.

   ```sh
   npm --prefix frontend start
   ```

   Open [http://127.0.0.1:5173](http://127.0.0.1:5173).

## REST API

Success responses have a `data` property. Create requests return HTTP 201. Errors have an `error.message` and validation errors include `error.fields`. The API uses 404 for missing rows, 409 for conflicts and 422 for validation failures. Resource paths use integer database IDs. Requests with bodies use JSON and PATCH accepts a subset of editable fields.

| Method and path | Inputs or behavior |
| --- | --- |
| POST /employees | `employee_id`, `employee_name`, `email`, `department`, optional `employment_status` |
| GET /employees | Optional `department` filter |
| GET /employees/{id} | Employee and assigned assets |
| PATCH /employees/{id} | Editable employee fields |
| POST /assets | `asset_code`, `asset_name`, `asset_category`, `brand`, `model`, `serial_number`, `purchase_date`, `purchase_price`, `warranty_expiry_date`, optional `notes` |
| GET /assets | `category`, `status`, `assigned_employee_id`, `search`, `sort` |
| GET /assets/{id} | Asset details and assigned employee name |
| PATCH /assets/{id} | Editable asset fields including `asset_status` |
| POST /assets/{id}/assign | `{"employee_id": 1}` |
| POST /assets/{id}/unassign | No body |
| POST /subscriptions | `subscription_name`, `service_provider`, `subscription_category`, `subscription_cost`, `billing_cycle`, `subscription_start_date`, `next_renewal_date`, `total_licenses`, `used_licenses`, optional `subscription_status`, `auto_renewal`, `notes` |
| GET /subscriptions | `status`, `billing_cycle`, `search` |
| GET /subscriptions/{id} | Details and license utilization |
| PATCH /subscriptions/{id} | Editable subscription fields |
| POST /subscriptions/{id}/renew | No body. Advances one billing cycle |
| GET /dashboard/summary | Asset counts, category distribution, expense metrics and warranty list |
| GET /dashboard/expenses | Recurring costs, category breakdown and estimated unused cost |
| GET /dashboard/upcoming-renewals | Active subscriptions due within 30 days |

Dates use `YYYY-MM-DD`. Money inputs accept decimal strings or JSON numbers. `auto_renewal` is a JSON boolean. Asset sorting accepts `asset_code`, `purchase_price`, `-purchase_price`, `purchase_date` and `-purchase_date`. Use URL encoding for names and statuses with spaces.

## Business logic

- Asset assignment locks the asset and target employee rows in one transaction. Available assets can be assigned to active employees. Unassignment returns the asset to Available. An existing assignment remains visible when an employee becomes inactive.
- Renewal advances the stored renewal date by 1, 3, 6 or 12 calendar months. If the target month has fewer days, it uses that month’s last day. The resulting date becomes the base for the next renewal.
- MySQL stores INR currency as `DECIMAL(14,2)`. The backend computes active subscription annual cost using integer billing multipliers and divides annual totals by 12 for monthly equivalents. Display totals round to paise after aggregation.
- Utilization is used licenses divided by total licenses. Values below 50% are flagged. Active unused licenses are counted in the dashboard. Estimated monthly unused cost is monthly cost times unused license share. This estimate may differ from achievable savings.
- The IST date window is inclusive from today through 30 days ahead. Renewals require Active status. Warranties exclude retired assets.
- Lists are intended for a small internal inventory and return all matching records. The demo uses a local development server and has no account login or payment processing. Auto-renewal is informational.

## Verify

Run `python -m unittest discover -s tests -v` and `npm --prefix frontend run check`.

From the dashboard, open an available asset and assign it to an active employee. Verify it appears in that employee’s profile, then unassign it. Open an active subscription, renew it, and verify the date advances by one billing cycle. Review warranty dates and utilization highlights using the seeded records.


## Submission status

The schema, sample data and API workflows were verified against MySQL 8.0. The automated unit tests and the frontend syntax checks passed. Browser capture was blocked by the available browser environment. The five required captures are the dashboard, IT asset list, IT asset detail, subscription list and subscription detail. With both servers running, open those pages using the seeded records and save the PNGs in `screenshots/`. Public GitHub publishing and delivery to PayAssured are pending.

