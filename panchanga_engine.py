"""Generate location-specific Drik Panchanga snapshots for SVM.

This module calculates astronomical Panchanga facts only. It does NOT decide
Sampradaya festival dates or mark events verified. Festival conventions belong
in the separately reviewed festival_rules.json registry.
"""
from __future__ import annotations
import argparse
import json
from datetime import date, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from datetime_helper import Date, gregorian_to_jd, format_local_hm
import panchanga

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "panchanga_config.json"
OUTPUT = ROOT / "panchanga"
TITHI_NAMES = [
    "Śukla Pratipadā","Śukla Dvitīyā","Śukla Tṛtīyā","Śukla Caturthī",
    "Śukla Pañcamī","Śukla Ṣaṣṭhī","Śukla Saptamī","Śukla Aṣṭamī",
    "Śukla Navamī","Śukla Daśamī","Śukla Ekādaśī","Śukla Dvādaśī",
    "Śukla Trayodaśī","Śukla Caturdaśī","Pūrṇimā",
    "Kṛṣṇa Pratipadā","Kṛṣṇa Dvitīyā","Kṛṣṇa Tṛtīyā","Kṛṣṇa Caturthī",
    "Kṛṣṇa Pañcamī","Kṛṣṇa Ṣaṣṭhī","Kṛṣṇa Saptamī","Kṛṣṇa Aṣṭamī",
    "Kṛṣṇa Navamī","Kṛṣṇa Daśamī","Kṛṣṇa Ekādaśī","Kṛṣṇa Dvādaśī",
    "Kṛṣṇa Trayodaśī","Kṛṣṇa Caturdaśī","Amāvāsyā"
]
NAKSHATRA_NAMES = [
    "Aśvinī","Bharaṇī","Kṛttikā","Rohiṇī","Mṛgaśīrṣa","Ārdrā","Punarvasu",
    "Puṣya","Āśleṣā","Maghā","Pūrvaphalgunī","Uttaraphalgunī","Hasta",
    "Citrā","Svātī","Viśākhā","Anurādhā","Jyeṣṭhā","Mūla","Pūrvāṣāḍhā",
    "Uttarāṣāḍhā","Śravaṇa","Dhaniṣṭhā","Śatabhiṣaj","Pūrvabhādrapadā",
    "Uttarabhādrapadā","Revatī"
]
MASA_NAMES = ["Caitra","Vaiśākha","Jyeṣṭha","Āṣāḍha","Śrāvaṇa","Bhādrapada",
              "Āśvina","Kārtika","Mārgaśīrṣa","Pauṣa","Māgha","Phālguna"]
# Tamil solar months correspond to sidereal solar signs (Mesha through Meena).
TAMIL_SOLAR_MONTHS = ["Chithirai","Vaikasi","Aani","Aadi","Aavani","Purattasi",
                      "Aippasi","Karthigai","Margazhi","Thai","Maasi","Panguni"]

def masa_name_for_number(masa_number: int) -> str:
    """Return the lunar-month label for the one-based masa number from drik-panchanga."""
    return MASA_NAMES[(int(masa_number) - 1) % 12]

def load_config():
    config=json.loads(CONFIG.read_text(encoding="utf-8"))
    if config.get("timezone") != "Asia/Kolkata":
        raise ValueError("SVM currently requires Asia/Kolkata profiles")
    if not config.get("locations"):
        raise ValueError("At least one location profile is required")
    return config

def compute_day(day: date, location: dict) -> dict:
    panchanga.set_coordinate_selection("citra")
    place=panchanga.Place(float(location["latitude"]),float(location["longitude"]),5.5)
    jd=gregorian_to_jd(Date(day.year,day.month,day.day))
    tithi_result=panchanga.tithi(jd,place)
    nak_result=panchanga.nakshatra(jd,place)
    masa_result=panchanga.masa(jd,place,amanta=True)
    sunrise_jd=panchanga.sunrise(jd,place)
    # raasi() returns the Lahiri sidereal solar sign at the instant supplied.
    # Tamil month is the solar sign prevailing at local sunrise.
    solar_rasi=int(panchanga.raasi(sunrise_jd))
    tamil_month_index=(solar_rasi-1)%12
    tamil_month=TAMIL_SOLAR_MONTHS[tamil_month_index]
    sunset_jd=panchanga.sunset(jd,place)
    tithi_number=int(tithi_result[0])
    nak_number=int(nak_result[0])
    masa_number=int(masa_result[0]) % 12
    return {
        "civil_date":day.isoformat(),
        "location_id":location["id"],
        "location_name":location["name"],
        "latitude":float(location["latitude"]),
        "longitude":float(location["longitude"]),
        "timezone":"Asia/Kolkata",
        "ayanamsa":"Lahiri sidereal (drik-panchanga raasi/nakshatra functions)",
        "month_system":"amanta",
        "tithi_number":tithi_number,
        "tithi_name":TITHI_NAMES[(tithi_number-1)%30],
        "paksha":"śukla" if tithi_number<=15 else "kṛṣṇa",
        "nakshatra_number":nak_number,
        "nakshatra_name":NAKSHATRA_NAMES[(nak_number-1)%27],
        "masa_number":masa_number,
        "masa_name":masa_name_for_number(masa_number),
        "tamil_month":tamil_month,
        "tamil_month_number":tamil_month_index+1,
        "tamil_solar_rasi":solar_rasi,
        "tamil_month_basis":"Lahiri sidereal solar sign at local sunrise",
        "adhika_masa":bool(masa_result[1]),
        "sunrise_utc_jd":float(sunrise_jd),
        "sunset_utc_jd":float(sunset_jd),
        "tithi_end_utc_jd":float(tithi_result[1]),
        "nakshatra_end_utc_jd":float(nak_result[1]),
        "engine":"drik-panchanga",
        "engine_version":"2.x (pinned by requirements)",
        "calculation_status":"calculated_not_festival_verified"
    }

def generate(start: date, end: date, locations: list[dict]):
    if end < start: raise ValueError("end date precedes start date")
    OUTPUT.mkdir(exist_ok=True)
    total=0
    for location in locations:
        rows=[]
        current=start
        while current<=end:
            rows.append(compute_day(current,location))
            current += timedelta(days=1)
        payload={
            "schema_version":1,
            "generated_for":{"start":start.isoformat(),"end":end.isoformat()},
            "location":location,
            "source_engine":"drik-panchanga (Swiss Ephemeris based)",
            "calculation_notice":"Astronomical Panchanga output only. This is not a Sampradaya calendar or temple confirmation.",
            "records":rows
        }
        path=OUTPUT/f"{location['id']}-{start.year}-{end.year}.json"
        path.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        total += len(rows)
        print(f"{location['id']}: {len(rows)} days -> {path}")
    print(f"Generated {total} location-days.")
    return total

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--start",default="2027-01-01")
    parser.add_argument("--end",default="2035-12-31")
    args=parser.parse_args()
    config=load_config()
    generate(date.fromisoformat(args.start),date.fromisoformat(args.end),config["locations"])

if __name__=="__main__": main()
