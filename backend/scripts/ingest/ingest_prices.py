# ingest_prices.py
import requests, pandas as pd, logging, time
from supabase import create_client

url = "https://YOUR-SUPABASE-PROJECT.supabase.co"
key = "SUPABASE_SERVICE_KEY"
supabase = create_client(url, key)

DATA_GOV_API = "https://data.gov.in/api/mandi/prices"

def fetch_prices(crop="Wheat", state="Delhi"):
    retries = 3
    for i in range(retries):
        try:
            r = requests.get(DATA_GOV_API, params={"crop": crop, "state": state}, timeout=10)
            if r.status_code == 200:
                return r.json()
        except Exception as e:
            logging.error(f"Price fetch failed {i+1}/{retries}: {e}")
            time.sleep(2)
    return None

def store_prices(data):
    for entry in data.get("records", []):
        supabase.table("crop_prices").insert({
            "crop_name": entry["commodity"],
            "price": entry["modal_price"],
            "location": entry["market"],
            "source": "data.gov.in",
            "timestamp": entry["arrival_date"]
        }).execute()

if __name__ == "__main__":
    prices = fetch_prices("Wheat", "Delhi")
    if prices:
        store_prices(prices)
        print("Prices stored ✅")
    else:
        print("Price fetch failed ❌")
