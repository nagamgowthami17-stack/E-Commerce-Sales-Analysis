"""Build the SQLite analytics database and dashboard charts."""

from pathlib import Path
import re
import sqlite3

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CLEAN_PATH = PROJECT_ROOT / "data" / "cleaned_ecommerce_sales.csv"
DATABASE_PATH = PROJECT_ROOT / "data" / "ecommerce.db"
STATIC_PATH = PROJECT_ROOT / "static"


def infer_category(description: str) -> str:
    """Assign a transparent, approximate category from a product description."""
    text = str(description).upper()
    categories = (
        ("Kitchenware", r"\b(?:MUGS?|CUPS?|PLATES?|BOWLS?|KITCHEN|CUTLERY|TEA|COFFEE)\b"),
        ("Lighting", r"\b(?:LAMPS?|LIGHTS?|CANDLES?|HOLDERS?)\b|CANDLEHOLDERS?"),
        ("Bags & Accessories", r"\b(?:BAGS?|PURSES?|WALLETS?|UMBRELLAS?|SCARVES|JEWELLERY|JEWELRY|NECKLACES?)\b"),
        ("Toys & Games", r"\b(?:TOYS?|DOLLS?|GAMES?|PLAYING CARD|PUZZLES?)\b"),
        ("Home Decor", r"\b(?:HEARTS?|DECORATIONS?|ORNAMENTS?|FRAMES?|WREATHS?|VINTAGE|CUSHIONS?)\b"),
        ("Stationery", r"\b(?:PAPER|PENCILS?|PENS?|NOTEBOOKS?|CARDS?|BOOKS?)\b"),
        ("Gifts", r"\b(?:GIFTS?|WRAP|RIBBONS?|BOXES|CHRISTMAS)\b"),
    )
    for category, pattern in categories:
        if re.search(pattern, text):
            return category
    return "Other"


def build_analytics(clean_path: Path = CLEAN_PATH, database_path: Path = DATABASE_PATH) -> None:
    """Create/replace the sales table and four PNG charts from cleaned data."""
    if not clean_path.is_file():
        raise FileNotFoundError(f"Cleaned dataset not found: {clean_path}. Run clean_data.py first.")

    data = pd.read_csv(
        clean_path,
        parse_dates=["InvoiceDate"],
        dtype={"InvoiceNo": "string", "StockCode": "string", "CustomerID": "string"},
        low_memory=False,
    )
    required = {"InvoiceNo", "StockCode", "Description", "Quantity", "InvoiceDate", "UnitPrice", "CustomerID", "Country", "Revenue"}
    missing_columns = required.difference(data.columns)
    if missing_columns:
        raise ValueError(f"Cleaned dataset is missing columns: {', '.join(sorted(missing_columns))}")

    data["Category"] = data["Description"].map(infer_category)
    data["Month"] = data["InvoiceDate"].dt.strftime("%Y-%m")
    data["CustomerID"] = data["CustomerID"].fillna("Unknown").astype(str)
    data["Country"] = data["Country"].fillna("Unknown").astype(str)

    database_path.parent.mkdir(parents=True, exist_ok=True)
    STATIC_PATH.mkdir(parents=True, exist_ok=True)
    try:
        connection = sqlite3.connect(database_path)
        try:
            with connection:
                data.to_sql("sales", connection, if_exists="replace", index=False)
                connection.execute("CREATE INDEX IF NOT EXISTS idx_sales_invoiceno ON sales (InvoiceNo)")
                connection.execute("CREATE INDEX IF NOT EXISTS idx_sales_month ON sales (Month)")
                connection.execute("CREATE INDEX IF NOT EXISTS idx_sales_country ON sales (Country)")
        finally:
            connection.close()
    except sqlite3.Error as error:
        raise RuntimeError(f"Could not build analytics database at {database_path}: {error}") from error

    connection = sqlite3.connect(database_path)
    try:
        category_values = pd.read_sql_query(
            "SELECT Category, SUM(Revenue) AS Revenue FROM sales GROUP BY Category ORDER BY Revenue",
            connection,
        ).set_index("Category")["Revenue"]
        monthly_values = pd.read_sql_query(
            "SELECT Month, SUM(Revenue) AS Revenue FROM sales GROUP BY Month ORDER BY Month",
            connection,
        ).set_index("Month")["Revenue"]
        product_values = pd.read_sql_query(
            "SELECT Description, SUM(Revenue) AS Revenue FROM sales "
            "GROUP BY Description ORDER BY Revenue DESC LIMIT 10",
            connection,
        ).set_index("Description")["Revenue"].sort_values()
        country_values = pd.read_sql_query(
            "SELECT Country, SUM(Revenue) AS Revenue FROM sales GROUP BY Country ORDER BY Revenue DESC LIMIT 10",
            connection,
        ).set_index("Country")["Revenue"].sort_values()
    except sqlite3.Error as error:
        raise RuntimeError(f"Could not query chart data from {database_path}: {error}") from error
    finally:
        connection.close()

    sns.set_theme(style="whitegrid", palette="deep")
    chart_specs = (
        ("category_sales.png", category_values, "Revenue by inferred category", "Revenue (GBP)", "Category", "barh"),
        ("monthly_sales.png", monthly_values, "Monthly revenue trend", "Month", "Revenue (GBP)", "line"),
        ("top_products.png", product_values, "Top 10 products by revenue", "Revenue (GBP)", "Product", "barh"),
        ("country_sales.png", country_values, "Top 10 countries by revenue", "Revenue (GBP)", "Country", "barh"),
    )
    for filename, values, title, xlabel, ylabel, kind in chart_specs:
        height = 5.5 if kind == "line" else max(5.5, len(values) * 0.38)
        figure, axis = plt.subplots(figsize=(11, height))
        if kind == "line":
            values.plot(kind="line", marker="o", linewidth=2, ax=axis, color="#2563eb")
            axis.tick_params(axis="x", rotation=40)
        else:
            values.plot(kind="barh", ax=axis, color=sns.color_palette("deep", n_colors=len(values)))
        axis.set_title(title, loc="left", fontsize=15, fontweight="bold", pad=14)
        axis.set_xlabel(xlabel)
        axis.set_ylabel(ylabel)
        axis.spines[["top", "right"]].set_visible(False)
        figure.tight_layout()
        figure.savefig(STATIC_PATH / filename, dpi=150, bbox_inches="tight")
        plt.close(figure)

    print(f"Built sales table ({len(data):,} rows) and dashboard charts.")
    print(f"Database: {database_path}")
    print(f"Charts: {STATIC_PATH}")


if __name__ == "__main__":
    build_analytics()
