import json
import math
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "01_Database" / "automotive_industry_companies.db"
OUT = ROOT / "public" / "unternehmen.geojson"

def export():
    if not DB.is_file():
        raise FileNotFoundError(DB)
    with sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute("""
            SELECT l.*, c.name, c.website, c.description, s.name_de AS size
            FROM location l JOIN company c USING(company_id)
            LEFT JOIN company_size s USING(size_id)
            ORDER BY l.location_id
        """).fetchall()
        features = []
        skipped = 0
        for r in rows:
            lat, lon = r["latitude"], r["longitude"]
            try:
                lat, lon = float(lat), float(lon)
                if not (math.isfinite(lat) and math.isfinite(lon)
                        and -90 <= lat <= 90 and -180 <= lon <= 180):
                    raise ValueError("Ungültige Koordinaten")
            except (TypeError, ValueError, OverflowError):
                skipped += 1
                continue
            props = {k: r[k] for k in (
                "company_id", "location_id", "name", "website", "description",
                "size", "city", "postal_code", "address_line_1", "address_line_2",
                "state_province_region", "country_code") if k in r.keys()}
            for key, link, lookup, col in (
                ("roles", "company_role", "supply_chain_role", "role_id"),
                ("categories", "company_category", "main_category", "maincategory_id"),
                ("subcategories", "company_subcategory", "subcategory", "subcategory_id"),
            ):
                props[key] = ", ".join(x[0] for x in db.execute(
                    f"SELECT t.name_de FROM {link} j JOIN {lookup} t USING({col}) "
                    f"WHERE j.company_id=? ORDER BY t.{col}", (r["company_id"],)))
            features.append({"type": "Feature", "id": r["location_id"],
                             "geometry": {"type": "Point", "coordinates": [lon, lat]},
                             "properties": props})
    if not features:
        raise RuntimeError("Keine gültigen Standorte; Veröffentlichung abgebrochen.")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"type": "FeatureCollection", "features": features},
                              ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"{len(features)} Standorte exportiert; {skipped} übersprungen.")

if __name__ == "__main__":
    export()
