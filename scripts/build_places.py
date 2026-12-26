"""Rebuild plugin/jyotish/engine/places.sqlite from GeoNames (needs `pip install geonamescache`)."""
import sqlite3
import unicodedata
from pathlib import Path

import geonamescache

OUT = Path(__file__).parents[1] / "plugin/jyotish/engine/places.sqlite"
# GeoNames admin1 codes for Indian states.
INDIA = {"01": "Andaman and Nicobar", "02": "Andhra Pradesh", "03": "Assam", "05": "Chandigarh", "07": "Delhi",
         "09": "Gujarat", "10": "Haryana", "11": "Himachal Pradesh", "12": "Jammu and Kashmir", "13": "Kerala",
         "16": "Maharashtra", "17": "Manipur", "18": "Meghalaya", "19": "Karnataka", "20": "Nagaland",
         "21": "Odisha", "22": "Puducherry", "23": "Punjab", "24": "Rajasthan", "25": "Tamil Nadu",
         "26": "Tripura", "28": "West Bengal", "29": "Sikkim", "30": "Arunachal Pradesh", "31": "Mizoram",
         "33": "Goa", "34": "Bihar", "35": "Madhya Pradesh", "36": "Uttar Pradesh", "37": "Chhattisgarh",
         "38": "Jharkhand", "39": "Uttarakhand", "40": "Telangana", "41": "Ladakh"}


def fold(text):
    plain = unicodedata.normalize("NFKD", text)
    return "".join(c for c in plain if unicodedata.category(c) != "Mn" or ord(c) > 0x36F).casefold().strip()


def main():
    gc = geonamescache.GeonamesCache(min_city_population=1000)
    countries = gc.get_countries()
    states = {code: row["name"] for code, row in gc.get_us_states().items()}
    OUT.unlink(missing_ok=True)
    db = sqlite3.connect(OUT)
    db.execute("CREATE TABLE city(id INTEGER PRIMARY KEY, name, region, cc, country, lat, lon, tz, pop)")
    db.execute("CREATE TABLE alias(key, id, PRIMARY KEY(key, id)) WITHOUT ROWID")
    for c in gc.get_cities().values():
        cc, code = c["countrycode"], c["admin1code"]
        region = {"IN": INDIA, "US": states}.get(cc, {}).get(code, "")
        db.execute("INSERT INTO city VALUES(?,?,?,?,?,?,?,?,?)", (
            c["geonameid"], c["name"], region, cc, countries.get(cc, {}).get("name", cc),
            c["latitude"], c["longitude"], c["timezone"], c["population"]))
        names = {c["name"]} | {n for n in c["alternatenames"] if len(n) > 3 and (cc == "IN" or n.isascii())}
        db.executemany("INSERT OR IGNORE INTO alias VALUES(?,?)", [(fold(n), c["geonameid"]) for n in names if n])
    db.commit()
    db.execute("VACUUM")
    db.close()
    print(OUT, OUT.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
