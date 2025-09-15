# ingest_weather.py
import requests, time, logging
from supabase import create_client, Client

# Supabase init
url = "https://YOUR-SUPABASE-PROJECT.supabase.co"
key = "SUPABASE_SERVICE_KEY"
supabase: Client = create_client(url, key)

IMD_ENDPOINT = "https://mausam.imd.gov.in/api/weather/city"

def fetch_weather(city):
    retries = 3
    for i in range(retries):
        try:
            r = requests.get(f"{IMD_ENDPOINT}/{city}", timeout=10)
            if r.status_code == 200:
                return r.json()
        except Exception as e:
            logging.error(f"Weather fetch failed {i+1}/{retries}: {e}")
            time.sleep(2)
    return None

def store_weather(city, data):
    supabase.table("weather").insert({
        "city": city,
        "data": data,
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
    }).execute()

if __name__ == "__main__":
    city = "Delhi"
    data = fetch_weather(city)
    if data:
        store_weather(city, data)
        print(f"Weather for {city} stored in Supabase ✅")
    else:
        print("Weather fetch failed ❌")
