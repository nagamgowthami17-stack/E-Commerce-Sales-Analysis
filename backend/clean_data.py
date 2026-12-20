"""Clean the original transaction CSV without modifying it."""

from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = PROJECT_ROOT / "data" / "data.csv"
CLEAN_PATH = PROJECT_ROOT / "data" / "cleaned_ecommerce_sales.csv"
REQUIRED_COLUMNS = {
    "InvoiceNo",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "UnitPrice",
    "CustomerID",
    "Country",
}


def clean_data(source_path: Path = SOURCE_PATH, output_path: Path = CLEAN_PATH) -> pd.DataFrame:
    """Return cleaned valid sales and save them to a separate CSV."""
    if not source_path.is_file():
        raise FileNotFoundError(f"Source dataset not found: {source_path}")

    data = pd.read_csv(
        source_path,
        encoding="ISO-8859-1",
        dtype={
            "InvoiceNo": "string",
            "StockCode": "string",
            "Description": "string",
            "CustomerID": "string",
            "Country": "string",
        },
    )
    missing_columns = REQUIRED_COLUMNS.difference(data.columns)
    if missing_columns:
        raise ValueError(f"Dataset is missing required columns: {', '.join(sorted(missing_columns))}")

    data = data.drop_duplicates().copy()
    data["Description"] = data["Description"].astype("string").str.strip()
    data["Country"] = data["Country"].astype("string").str.strip()
    data["InvoiceNo"] = data["InvoiceNo"].astype("string").str.strip()
    data["StockCode"] = data["StockCode"].astype("string").str.strip()
    data["InvoiceDate"] = pd.to_datetime(data["InvoiceDate"], errors="coerce")
    data["Quantity"] = pd.to_numeric(data["Quantity"], errors="coerce")
    data["UnitPrice"] = pd.to_numeric(data["UnitPrice"], errors="coerce")

    data = data.dropna(subset=["Description", "InvoiceDate", "Quantity", "UnitPrice"])
    data = data[
        data["Description"].ne("")
        & data["InvoiceNo"].notna()
        & data["StockCode"].notna()
        & data["Quantity"].gt(0)
        & data["UnitPrice"].gt(0)
        & ~data["InvoiceNo"].str.upper().str.startswith("C", na=False)
    ].copy()

    data["Country"] = data["Country"].replace("", pd.NA).fillna("Unknown")
    data["CustomerID"] = data["CustomerID"].astype("string").str.strip().replace("", pd.NA).fillna("Unknown")

    # Cap only the extreme 0.1% tail; this limits obvious data-entry spikes while
    # retaining the affected sales rows and keeping revenue internally consistent.
    quantity_limit = np.floor(data["Quantity"].quantile(0.999))
    data["Quantity"] = np.minimum(data["Quantity"], quantity_limit).astype("int64")
    data["UnitPrice"] = np.minimum(data["UnitPrice"], data["UnitPrice"].quantile(0.999)).round(4)
    data["Revenue"] = data["Quantity"] * data["UnitPrice"]

    output_path.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(output_path, index=False, date_format="%Y-%m-%d %H:%M:%S")
    print(f"Saved {len(data):,} cleaned sales rows to {output_path}")
    return data


if __name__ == "__main__":
    clean_data()
