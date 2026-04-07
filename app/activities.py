from __future__ import annotations

import sqlite3
import pandas as pd
from pathlib import Path
from temporalio import activity

@activity.defn
def generate_csv_activity() -> str:
    from app.generate_fake_csv import main as generate_csv_main

    generate_csv_main()
    return "data/raw/orders_fake_10mb.csv"

@activity.defn
def load_csv_to_db_activity(csv_path: str) -> str:
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    df = pd.read_csv(path)
    
    conn = sqlite3.connect("data/local_database.db")
    df.to_sql("orders_raw", conn, if_exists="replace", index=False)
    inserted_count = len(df)
    conn.close()

    return f"Inserted {inserted_count} documents into SQLite"

@activity.defn
def aggregate_orders_activity() -> list[dict]:
    conn = sqlite3.connect("data/local_database.db")
    
    query = """
        SELECT status, COUNT(*) as total_orders, SUM(amount) as total_amount
        FROM orders_raw
        GROUP BY status
        ORDER BY total_amount DESC
    """
    
    df = pd.read_sql_query(query, conn)
    conn.close()

    normalized = []
    for _, row in df.iterrows():
        normalized.append(
            {
                "status": row["status"],
                "total_orders": int(row["total_orders"]),
                "total_amount": round(float(row["total_amount"]), 2),
            }
        )

    return normalized