"""Flask application for the E-Commerce Sales Analysis dashboard."""

import logging
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from flask import Flask, jsonify, render_template

from backend.analytics import build_analytics
from backend.clean_data import CLEAN_PATH, clean_data

PROJECT_ROOT = Path(__file__).resolve().parent
DATABASE_PATH = PROJECT_ROOT / "data" / "ecommerce.db"
CHARTS = ("category_sales.png", "monthly_sales.png", "top_products.png", "country_sales.png")
REQUIRED_DB_COLUMNS = {"InvoiceNo", "StockCode", "Description", "Quantity", "InvoiceDate", "UnitPrice", "CustomerID", "Country", "Revenue", "Category", "Month"}

app = Flask(__name__, template_folder=str(PROJECT_ROOT / "templates"), static_folder=str(PROJECT_ROOT / "static"))
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def connect_database() -> sqlite3.Connection:
    if not DATABASE_PATH.is_file():
        raise FileNotFoundError(f"Analytics database not found: {DATABASE_PATH}")
    connection = sqlite3.connect(DATABASE_PATH, timeout=15)
    connection.row_factory = sqlite3.Row
    return connection


def ensure_analytics_ready() -> None:
    """Build missing/stale local artifacts from the user's source dataset."""
    valid_database = False
    if DATABASE_PATH.is_file():
        try:
            with closing(connect_database()) as connection:
                columns = {row["name"] for row in connection.execute("PRAGMA table_info(sales)")}
                if REQUIRED_DB_COLUMNS.issubset(columns):
                    valid_database = connection.execute("SELECT 1 FROM sales LIMIT 1").fetchone() is not None
        except sqlite3.Error:
            logger.exception("Existing analytics database could not be opened; rebuilding it")

    missing_charts = any(not (PROJECT_ROOT / "static" / name).is_file() for name in CHARTS)
    if not valid_database:
        clean_data()
        build_analytics()
    elif missing_charts:
        if not CLEAN_PATH.is_file():
            clean_data()
        build_analytics()


ensure_analytics_ready()


@app.get("/")
def dashboard():
    return render_template("index.html")


@app.get("/api/dashboard")
def dashboard_data():
    queries = {
        "kpis": """
            SELECT ROUND(COALESCE(SUM(Revenue), 0), 2) AS total_revenue,
                   COUNT(DISTINCT InvoiceNo) AS total_orders,
                   COUNT(DISTINCT CASE WHEN CustomerID != 'Unknown' THEN CustomerID END) AS total_customers,
                   COUNT(DISTINCT StockCode) AS total_products
            FROM sales
        """,
        "top_products": """
            SELECT Description AS product, ROUND(SUM(Revenue), 2) AS revenue,
                   SUM(Quantity) AS units_sold
            FROM sales GROUP BY StockCode, Description
            ORDER BY revenue DESC LIMIT 10
        """,
        "categories": """
            SELECT Category AS category, ROUND(SUM(Revenue), 2) AS revenue
            FROM sales GROUP BY Category ORDER BY revenue DESC
        """,
        "countries": """
            SELECT Country AS country, ROUND(SUM(Revenue), 2) AS revenue,
                   COUNT(DISTINCT InvoiceNo) AS orders
            FROM sales GROUP BY Country ORDER BY revenue DESC LIMIT 10
        """,
        "monthly": """
            SELECT Month AS month, ROUND(SUM(Revenue), 2) AS revenue
            FROM sales GROUP BY Month ORDER BY Month
        """,
    }
    try:
        with closing(connect_database()) as connection:
            result = {
                name: dict(connection.execute(query).fetchone())
                if name == "kpis"
                else [dict(row) for row in connection.execute(query).fetchall()]
                for name, query in queries.items()
            }
        return jsonify(result)
    except (sqlite3.Error, OSError):
        logger.exception("Failed to load dashboard data from SQLite")
        return jsonify({"error": "Dashboard data is temporarily unavailable."}), 500


@app.get("/api/insights")
def sales_insights():
    try:
        with closing(connect_database()) as connection:
            total_revenue = connection.execute("SELECT COALESCE(SUM(Revenue), 0) FROM sales").fetchone()[0]
            category = connection.execute(
                "SELECT Category, SUM(Revenue) AS revenue FROM sales GROUP BY Category ORDER BY revenue DESC LIMIT 1"
            ).fetchone()
            country = connection.execute(
                "SELECT Country, SUM(Revenue) AS revenue FROM sales GROUP BY Country ORDER BY revenue DESC LIMIT 1"
            ).fetchone()
            month = connection.execute(
                "SELECT Month, SUM(Revenue) AS revenue FROM sales GROUP BY Month ORDER BY revenue DESC LIMIT 1"
            ).fetchone()
            product = connection.execute(
                "SELECT Description, SUM(Quantity) AS units FROM sales "
                "GROUP BY StockCode, Description ORDER BY units DESC LIMIT 1"
            ).fetchone()

        insights = []
        if category and total_revenue:
            share = category["revenue"] / total_revenue * 100
            insights.append({
                "title": "Leading inferred category",
                "detail": f"{category['Category']} generated GBP {category['revenue']:,.2f} ({share:.1f}% of recorded revenue).",
            })
        if country:
            insights.append({
                "title": "Highest-revenue country",
                "detail": f"{country['Country']} recorded GBP {country['revenue']:,.2f} in revenue.",
            })
        if month:
            insights.append({
                "title": "Strongest revenue month",
                "detail": f"{month['Month']} had the highest recorded monthly revenue at GBP {month['revenue']:,.2f}.",
            })
        if product:
            insights.append({
                "title": "Most units sold",
                "detail": f"{product['Description']} led by quantity, with {int(product['units']):,} units sold.",
            })
        return jsonify({"insights": insights})
    except (sqlite3.Error, OSError):
        logger.exception("Failed to calculate sales insights from SQLite")
        return jsonify({"error": "Sales insights are temporarily unavailable."}), 500


@app.get("/health")
def health():
    try:
        with closing(connect_database()) as connection:
            connection.execute("SELECT 1 FROM sales LIMIT 1").fetchone()
        return jsonify({"status": "ok", "database": "connected"})
    except (sqlite3.Error, OSError):
        logger.exception("Health check could not connect to SQLite")
        return jsonify({"status": "error", "database": "unavailable"}), 503


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=False)