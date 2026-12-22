#!/usr/bin/env python3
"""
Zestora Data Import Script

Imports the provided restaurant and dish datasets into SQLite.
Handles missing optional fields, validates records, avoids duplicate imports,
preserves relationships, reports invalid records, and is safely rerunnable.

Dataset sources (already extracted in ./scripts/data/):
- restaurants.json / restaurants.csv
- dishes.json / dishes.csv
- intents.json
"""

import json
import os
import csv
import sqlite3
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).parent.parent
# Data directory (files extracted from ZIP into this folder)
DATA_DIR = BASE_DIR / "scripts" / "data"

def ensure_data():
    """Check if data is available."""
    if not DATA_DIR.exists():
        print(f"[WARN] Data directory not found: {DATA_DIR}")
        return False
    # Check for existing data files
    if not (DATA_DIR / "restaurants.json").exists() and not (DATA_DIR / "restaurants.csv").exists():
        print(f"[WARN] Restaurant data files not found in {DATA_DIR}")
        return False
    return True

def get_db_connection(db_path="zestora.db"):
    """Get a persistent SQLite connection."""
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def import_restaurants_sqlite(db_path="zestora.db"):
    """Import restaurants from JSON/CSV into SQLite."""
    conn = get_db_connection(db_path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS restaurants (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            city TEXT,
            cuisine TEXT,
            description TEXT,
            lat REAL,
            lng REAL,
            rating REAL,
            open_hours TEXT,
            is_open INTEGER DEFAULT 1,
            price_band INTEGER,
            created_at DATETIME
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS restaurants_import_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            restaurant_id TEXT,
            status TEXT,
            message TEXT,
            imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()

    for filepath in [DATA_DIR / "restaurants.json", DATA_DIR / "restaurants.csv"]:
        if not filepath.exists():
            print(f"[SKIP] {filepath.name} not found")
            continue

        if filepath.suffix == ".json":
            with open(filepath, "r", encoding="utf-8") as f:
                records = json.load(f)
        else:
            with open(filepath, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                records = list(reader)

        print(f"[IMPORT] Processing {filepath.name}: {len(records)} records")

        for i, record in enumerate(records):
            # Normalize fields
            rid = record.get("id", "").strip()
            if not rid:
                rid = f"R{i+1:04d}"
                print(f"[WARN] Missing id in record {i}, generated {rid}")

            try:
                name = record.get("name", "").strip() or None
                city = record.get("city", "").strip() or None
                cuisine = record.get("cuisine", "").strip() or None
                description = record.get("description", "").strip() or None
                lat = record.get("lat", None)
                lng = record.get("lng", None)
                rating = record.get("rating", None)
                open_hours = record.get("open_hours", "10:00-23:00").strip() or "10:00-23:00"
                is_open = record.get("is_open", True)
                if isinstance(is_open, str):
                    is_open = is_open.lower() in ("true", "1", "yes")
                elif isinstance(is_open, bool):
                    pass
                else:
                    is_open = bool(is_open)
                price_band = record.get("price_band", None)
                if price_band is not None:
                    try:
                        price_band = int(price_band)
                    except (ValueError, TypeError):
                        price_band = None

                # Validate lat/lng types
                if lat is not None:
                    try:
                        lat = float(lat)
                    except (ValueError, TypeError):
                        lat = None
                if lng is not None:
                    try:
                        lng = float(lng)
                    except (ValueError, TypeError):
                        lng = None
                if rating is not None:
                    try:
                        rating = float(rating)
                    except (ValueError, TypeError):
                        rating = None
                if price_band is not None:
                    try:
                        price_band = int(price_band)
                    except (ValueError, TypeError):
                        price_band = None

                # Check for duplicate
                existing = conn.execute("SELECT id FROM restaurants WHERE id = ?", (rid,)).fetchone()
                if existing:
                    conn.execute("""
                        UPDATE restaurants SET name=?, city=?, cuisine=?, description=?, lat=?, lng=?, rating=?, open_hours=?, is_open=?, price_band=?, created_at=CURRENT_TIMESTAMP
                        WHERE id=?
                    """, (name, city, cuisine, description, lat, lng, rating, open_hours, is_open, price_band, rid))
                    conn.execute("INSERT INTO restaurants_import_log (restaurant_id, status, message) VALUES (?, 'updated', 'Duplicate import rerun')", (rid,))
                else:
                    conn.execute("""
                        INSERT INTO restaurants (id, name, city, cuisine, description, lat, lng, rating, open_hours, is_open, price_band, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                    """, (rid, name, city, cuisine, description, lat, lng, rating, open_hours, is_open, price_band))

            except Exception as e:
                conn.execute("INSERT INTO restaurants_import_log (restaurant_id, status, message) VALUES (?, 'error', ?)", (rid, str(e)))
                print(f"[ERROR] Record {i} ({rid}): {e}")

        conn.commit()

    # Print summary
    total = conn.execute("SELECT COUNT(*) FROM restaurants").fetchone()[0]
    imported = conn.execute("SELECT COUNT(*) FROM restaurants_import_log WHERE status='imported'").fetchone()[0]
    updated = conn.execute("SELECT COUNT(*) FROM restaurants_import_log WHERE status='updated'").fetchone()[0]
    errors = conn.execute("SELECT COUNT(*) FROM restaurants_import_log WHERE status='error'").fetchone()[0]
    print(f"[SUMMARY] Restaurants: {total} total ({imported} imported, {updated} updated, {errors} errors)")

    return conn

def import_dishes_sqlite(db_path="zestora.db"):
    """Import dishes from JSON/CSV into SQLite."""
    conn = get_db_connection(db_path)
    
    # Ensure restaurants table exists and has data
    rest_count = conn.execute("SELECT COUNT(*) FROM restaurants").fetchone()[0]
    if rest_count == 0:
        print("[ERROR] No restaurants found. Import restaurants first.")
        return conn

    conn.execute("""
        CREATE TABLE IF NOT EXISTS dishes (
            id TEXT PRIMARY KEY,
            restaurant_id TEXT,
            name TEXT,
            veg_type TEXT,
            jain_friendly INTEGER DEFAULT 0,
            spice_level INTEGER,
            allergens TEXT,
            price INTEGER,
            prep_minutes INTEGER,
            rating REAL,
            created_at DATETIME,
            FOREIGN KEY (restaurant_id) REFERENCES restaurants(id)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS dishes_import_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            dish_id TEXT,
            restaurant_id TEXT,
            status TEXT,
            message TEXT,
            imported_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()

    for filepath in [DATA_DIR / "dishes.json", DATA_DIR / "dishes.csv"]:
        if not filepath.exists():
            print(f"[SKIP] {filepath.name} not found")
            continue

        if filepath.suffix == ".json":
            with open(filepath, "r", encoding="utf-8") as f:
                records = json.load(f)
        else:
            with open(filepath, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                records = list(reader)

        print(f"[IMPORT] Processing {filepath.name}: {len(records)} records")

        for i, record in enumerate(records):
            try:
                did = record.get("id", "").strip()
                if not did:
                    did = f"D{i+1:04d}"
                    print(f"[WARN] Missing id in dish record {i}, generated {did}")

                rid = record.get("restaurant_id", "").strip()
                if not rid:
                    print(f"[WARN] Dish {did} missing restaurant_id, skipping")
                    conn.execute("INSERT INTO dishes_import_log (dish_id, restaurant_id, status, message) VALUES (?, ?, 'skipped', 'Missing restaurant_id')", (did, rid))
                    continue

                name = record.get("name", "").strip() or None
                veg_type = record.get("veg_type", "").strip() or None
                
                # Handle jain_friendly - JSON may have boolean or string
                jain_friendly_raw = record.get("jain_friendly", None)
                if jain_friendly_raw is not None:
                    if isinstance(jain_friendly_raw, bool):
                        jain_friendly = 1 if jain_friendly_raw else 0
                    elif isinstance(jain_friendly_raw, str):
                        jain_friendly = 1 if jain_friendly_raw.lower() in ("true", "1", "yes") else 0
                    elif isinstance(jain_friendly_raw, (int, float)):
                        jain_friendly = 1 if jain_friendly_raw != 0 else 0
                    else:
                        jain_friendly = 0
                else:
                    jain_friendly = 0

                spice_level = record.get("spice_level", None)
                if spice_level is not None:
                    try:
                        spice_level = int(spice_level)
                    except (ValueError, TypeError):
                        spice_level = None

                # Handle allergens - JSON may already be a list, CSV may be semicolon-separated
                allergens_raw = record.get("allergens", "[]")
                if isinstance(allergens_raw, list):
                    # JSON already parsed it as a list
                    allergens = allergens_raw
                elif isinstance(allergens_raw, str):
                    try:
                        # Try JSON parse
                        allergens = json.loads(allergens_raw)
                        if not isinstance(allergens, list):
                            raise ValueError
                    except (json.JSONDecodeError, ValueError):
                        # Semicolon-separated
                        allergens = [x.strip() for x in allergens_raw.split(";") if x.strip()]
                else:
                    allergens = []
                
                allergens_str = json.dumps(allergens)

                price = record.get("price", None)
                if price is not None:
                    try:
                        price = int(price)
                    except (ValueError, TypeError):
                        price = None

                prep_minutes = record.get("prep_minutes", None)
                if prep_minutes is not None:
                    try:
                        prep_minutes = int(prep_minutes)
                    except (ValueError, TypeError):
                        prep_minutes = None

                rating = record.get("rating", None)
                if rating is not None:
                    try:
                        rating = float(rating)
                    except (ValueError, TypeError):
                        rating = None

                # Validate foreign key exists
                rest_exists = conn.execute("SELECT id FROM restaurants WHERE id = ?", (rid,)).fetchone()
                if not rest_exists:
                    conn.execute("INSERT INTO dishes_import_log (dish_id, restaurant_id, status, message) VALUES (?, ?, 'skipped', 'Restaurant not found: ?')", (did, rid, rid))
                    print(f"[SKIP] Dish {did}: Restaurant {rid} not found")
                    continue

                # Check for duplicate
                existing = conn.execute("SELECT id FROM dishes WHERE id = ?", (did,)).fetchone()
                if existing:
                    conn.execute("""
                        UPDATE dishes SET restaurant_id=?, name=?, veg_type=?, jain_friendly=?, spice_level=?, allergens=?, price=?, prep_minutes=?, rating=?, created_at=CURRENT_TIMESTAMP
                        WHERE id=?
                    """, (rid, name, veg_type, jain_friendly, spice_level, allergens_str, price, prep_minutes, rating, did))
                    conn.execute("INSERT INTO dishes_import_log (dish_id, restaurant_id, status, message) VALUES (?, ?, 'updated', 'Duplicate import rerun')", (did, rid))
                else:
                    conn.execute("""
                        INSERT INTO dishes (id, restaurant_id, name, veg_type, jain_friendly, spice_level, allergens, price, prep_minutes, rating, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                    """, (did, rid, name, veg_type, jain_friendly, spice_level, allergens_str, price, prep_minutes, rating))

            except Exception as e:
                conn.execute("INSERT INTO dishes_import_log (dish_id, restaurant_id, status, message) VALUES (?, ?, 'error', ?)", (did, rid, str(e)))
                print(f"[ERROR] Dish {did} record {i}: {e}")

        conn.commit()

    # Print summary
    total = conn.execute("SELECT COUNT(*) FROM dishes").fetchone()[0]
    imported = conn.execute("SELECT COUNT(*) FROM dishes_import_log WHERE status='imported'").fetchone()[0]
    updated = conn.execute("SELECT COUNT(*) FROM dishes_import_log WHERE status='updated'").fetchone()[0]
    skipped = conn.execute("SELECT COUNT(*) FROM dishes_import_log WHERE status='skipped'").fetchone()[0]
    errors = conn.execute("SELECT COUNT(*) FROM dishes_import_log WHERE status='error'").fetchone()[0]
    print(f"[SUMMARY] Dishes: {total} total ({imported} imported, {updated} updated, {skipped} skipped, {errors} errors)")

    return conn

def export_database_sqlite(db_path="zestora.db", output_path=None):
    """Export the SQLite database to SQL for Supabase."""
    conn = sqlite3.connect(db_path)
    cursor = conn.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name NOT LIKE '%import_log%'")
    statements = [row[0] for row in cursor]
    conn.close()
    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            for stmt in statements:
                if stmt.strip().upper().startswith("CREATE"):
                    f.write(stmt + ";\n")
        print(f"[EXPORT] SQL dump written to {output_path}")
    return statements

if __name__ == "__main__":
    print("=" * 60)
    print("Zestora Data Import Script")
    print("=" * 60)
    
    if not ensure_data():
        print("Cannot proceed without data files. Please download and extract the dataset first.")
        exit(1)
    
    print("\n[STEP 1] Importing restaurants...")
    r_conn = import_restaurants_sqlite(db_path="zestora.db")
    
    print("\n[STEP 2] Importing dishes...")
    d_conn = import_dishes_sqlite(db_path="zestora.db")
    
    print("\n[STEP 3] Verifying data integrity...")
    rest_count = r_conn.execute("SELECT COUNT(*) FROM restaurants").fetchone()[0]
    dish_count = d_conn.execute("SELECT COUNT(*) FROM dishes").fetchone()[0]
    print(f"  Restaurants: {rest_count}")
    print(f"  Dishes: {dish_count}")
    
    # Verify 120 restaurants, 3000 dishes
    assert rest_count >= 120, f"Expected at least 120 restaurants, got {rest_count}"
    assert dish_count >= 3000, f"Expected at least 3000 dishes, got {dish_count}"
    
    print("\n[DONE] Data import complete and validated.")
    
    # Optionally export to SQL for Supabase
    # export_database_sqlite(db_path="zestora.db", output_path="supabase_dump.sql")