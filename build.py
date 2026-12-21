"""Build the reproducible SQLite warehouse from the supplied extracts."""
import argparse
import csv
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCHEMAS = {
    "restaurants": "restaurant_id TEXT PRIMARY KEY, name TEXT, city TEXT, cuisine TEXT, rating REAL, avg_item_price REAL, onboarded_at TEXT",
    "campaigns": "campaign_id TEXT PRIMARY KEY, restaurant_id TEXT, start_date TEXT, end_date TEXT, cpc_bid_inr REAL, daily_budget_inr REAL, objective TEXT",
    "orders": "order_id TEXT PRIMARY KEY, restaurant_id TEXT, customer_id TEXT, city TEXT, order_ts TEXT, platform TEXT, app_version TEXT, payment_method TEXT, items_value_inr REAL, delivery_fee_inr REAL, discount_inr REAL, status TEXT",
    "ad_clicks": "click_id TEXT PRIMARY KEY, restaurant_id TEXT, customer_id TEXT, click_ts TEXT, campaign_id TEXT, cost_inr REAL, platform TEXT",
    "ad_impressions": "campaign_id TEXT, date TEXT, impressions INTEGER, viewable_impressions INTEGER, PRIMARY KEY(campaign_id,date)",
    "calendar": "date TEXT, city TEXT, rain_mm REAL, is_festival TEXT, festival_name TEXT, PRIMARY KEY(date,city)",
    "sessions": "city TEXT, date TEXT, platform TEXT, app_version TEXT, sessions INTEGER, PRIMARY KEY(city,date,platform,app_version)",
}

def build(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    scratch = target.with_suffix(".building")
    if scratch.exists():
        scratch.unlink()
    db = sqlite3.connect(scratch)
    db.execute("PRAGMA journal_mode=OFF")
    db.execute("PRAGMA synchronous=OFF")
    for table, schema in SCHEMAS.items():
        db.execute(f"CREATE TABLE {table} ({schema})")
        with (source / f"{table}.csv").open(newline="") as stream:
            reader = csv.reader(stream)
            columns = next(reader)
            # Explicitly preserve first occurrence of duplicate keys, and audit discarded rows.
            before = db.total_changes
            count = 0
            def rows():
                nonlocal count
                for row in reader:
                    count += 1
                    yield row
            db.executemany(f"INSERT OR IGNORE INTO {table} VALUES ({','.join('?' for _ in columns)})", rows())
            print(table, count, "loaded", db.total_changes-before, flush=True)
    db.executescript((ROOT / "models" / "warehouse.sql").read_text())
    db.commit()
    db.close()
    scratch.replace(target)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=ROOT.parent)
    parser.add_argument("--db", type=Path, default=ROOT / "output" / "boost.sqlite")
    args = parser.parse_args()
    build(args.source, args.db)
