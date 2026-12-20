# E-Commerce Sales Analysis

A Flask dashboard for exploring cleaned e-commerce transactions. The project keeps the supplied `data/data.csv` intact, builds a separate cleaned CSV and SQLite database, and generates four charts used by the dashboard.

## Features

- Removes exact duplicates, cancelled invoices, unusable descriptions/dates, and rows with non-positive or invalid quantities/prices.
- Preserves missing customer IDs as `Unknown` (they are excluded from the known-customer KPI).
- Caps the upper 0.1% tail of positive quantity and unit-price values at their respective 99.9th percentiles. Rows are retained and revenue is recalculated from the adjusted quantity and unit price.
- Calculates `Revenue = Quantity × UnitPrice`.
- Reports monetary values in GBP, matching the source dataset's sterling prices.
- Infers approximate product categories from description keywords. These are estimates, not source-dataset categories; unmatched descriptions are assigned to `Other`.
- Stores the cleaned sales rows in `data/ecommerce.db` (`sales` table).
- Provides revenue, order, customer and product KPIs; top products; category and country summaries; and data-derived business insights.
- Generates category, monthly, top-product and country revenue charts in `static/`.
- Includes JSON endpoints at `/api/dashboard`, `/api/insights`, and `/health`.

## Technologies

Python, Pandas, NumPy, Matplotlib, Seaborn, SQLite, Flask, HTML, CSS and JavaScript.

## Project files

```text
app.py
backend/
  analysis.py
  clean_data.py
  analytics.py
data/
  data.csv
  cleaned_ecommerce_sales.csv  # generated
  ecommerce.db                 # generated
static/
  category_sales.png           # generated
  monthly_sales.png            # generated
  top_products.png             # generated
  country_sales.png            # generated
  dashboard.js
  style.css
templates/
  index.html
requirements.txt
Procfile
```

## Run locally (Windows PowerShell)

Open a terminal in the project folder, then run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python backend\analysis.py
python backend\clean_data.py
python backend\analytics.py
python app.py
```

Visit **http://127.0.0.1:5000** (or the port set in the `PORT` environment variable). Flask also prepares the cleaned CSV, database and charts at startup if its database is missing, empty, or does not have the expected schema. You may rerun the three backend scripts in order whenever you want to rebuild all analytical outputs from the original CSV.

Check the API/database connection at **http://127.0.0.1:5000/health**. Dashboard data is returned by **http://127.0.0.1:5000/api/dashboard** and insight text by **http://127.0.0.1:5000/api/insights**.

## Deploy to Render

1. Push the project to a Git provider connected to Render. Make sure the original dataset is included at **`data/data.csv`**; the application needs it to build generated files when the database is absent or invalid. The app does not modify the source CSV.
2. In Render, choose **New → Web Service**, connect the repository, and set the service root to the project root.
3. Configure:

- **Build command:** `pip install -r requirements.txt && test -s data/data.csv`
- **Start command:** `gunicorn --bind 0.0.0.0:$PORT app:app`

The included `Procfile` contains the same command. Render supplies `PORT`; Gunicorn binds to that port on all network interfaces. At startup, the app checks the sales table and charts and rebuilds missing or invalid artifacts from the source dataset. Render's local filesystem is ephemeral, so attach a persistent disk if generated SQLite data must survive instance replacement. After deployment, open the Render URL and check `/health`, `/api/dashboard`, and `/api/insights`.
