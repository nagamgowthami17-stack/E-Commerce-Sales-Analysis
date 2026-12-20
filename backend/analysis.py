"""Print a concise data-quality profile for the original sales dataset."""

from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATH = PROJECT_ROOT / "data" / "data.csv"


def main() -> None:
    if not SOURCE_PATH.is_file():
        raise FileNotFoundError(f"Source dataset not found: {SOURCE_PATH}")
    data = pd.read_csv(SOURCE_PATH, encoding="ISO-8859-1")
    print("SOURCE DATASET")
    print(f"Path: {SOURCE_PATH}")
    print(f"Rows: {len(data):,} | Columns: {len(data.columns)}")
    print(f"Columns: {', '.join(data.columns)}")
    print("\nMissing values:")
    print(data.isna().sum().to_string())
    print(f"\nExact duplicate rows: {data.duplicated().sum():,}")
    print("\nNumeric summary:")
    print(data[["Quantity", "UnitPrice"]].describe().to_string())


if __name__ == "__main__":
    main()
