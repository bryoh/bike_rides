import requests
import sqlite3
from datetime import datetime
import time

class WeatherManager:
    def __init__(self, db_path: str = "cycling_data.db"):
        self.db_path = db_path

    def fetch_historical_weather(self, lat: float, lon: float, timestamp_str: str):
        # Open-Meteo Historical API: https://archive-api.open-meteo.com/v1/archive
        # Format: 2023-04-04T07:06:24+00:00
        dt = datetime.fromisoformat(timestamp_str)
        date_str = dt.strftime("%Y-%m-%d")
        
        # Check cache first
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT wind_speed, wind_direction, temperature 
                FROM weather_cache 
                WHERE lat = ? AND lon = ? AND timestamp = ?
            """, (round(lat, 4), round(lon, 4), timestamp_str))
            row = cursor.fetchone()
            if row:
                return {"wind_speed": row[0], "wind_direction": row[1], "temperature": row[2]}

        # If not cached, fetch from API
        print(f"Fetching weather for {lat}, {lon} at {timestamp_str}...")
        url = "https://archive-api.open-meteo.com/v1/archive"
        params: dict[str, str | float] = {
            "latitude": lat,
            "longitude": lon,
            "start_date": date_str,
            "end_date": date_str,
            "hourly": "temperature_2m,wind_speed_10m,wind_direction_10m",
            "wind_speed_unit": "ms"  # We use m/s for physics calculations
        }
        
        try:
            response = requests.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            # Find the closest hour
            hour_idx = dt.hour
            wind_speed = data["hourly"]["wind_speed_10m"][hour_idx]
            wind_direction = data["hourly"]["wind_direction_10m"][hour_idx]
            temp = data["hourly"]["temperature_2m"][hour_idx]
            
            # Cache it
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT OR IGNORE INTO weather_cache 
                    (lat, lon, timestamp, wind_speed, wind_direction, temperature)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (round(lat, 4), round(lon, 4), timestamp_str, wind_speed, wind_direction, temp))
                conn.commit()
            
            return {"wind_speed": wind_speed, "wind_direction": wind_direction, "temperature": temp}
        except Exception as e:
            print(f"Weather fetch failed: {e}")
            return None

    def backfill_weather(self):
        """Iterates through all segment efforts and populates weather_cache."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            # Select efforts without weather data
            cursor.execute("""
                SELECT se.effort_id, se.start_date, a.start_latlng 
                FROM segment_efforts se
                JOIN activities a ON se.activity_id = a.activity_id
                WHERE se.wind_speed IS NULL
            """)
            efforts = cursor.fetchall()
            
            print(f"Backfilling weather for {len(efforts)} efforts...")
            for eid, timestamp, latlng_str in efforts:
                if not latlng_str or latlng_str == "None":
                    continue
                
                # Strava stores latlng as "root=[lat, lon]" or similar
                try:
                    raw = latlng_str.replace("root=", "")
                    lat, lon = eval(raw)
                    res = self.fetch_historical_weather(lat, lon, timestamp)
                    if res:
                        cursor.execute("""
                            UPDATE segment_efforts 
                            SET wind_speed = ?, wind_direction = ?, temperature = ?
                            WHERE effort_id = ?
                        """, (res["wind_speed"], res["wind_direction"], res["temperature"], eid))
                        conn.commit()
                        time.sleep(0.5) # Be kind to Open-Meteo
                except Exception as e:
                    print(f"Failed effort {eid}: {e}")

if __name__ == "__main__":
    wm = WeatherManager()
    wm.backfill_weather()
