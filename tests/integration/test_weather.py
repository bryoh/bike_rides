import pytest
import responses
import json
from weather import WeatherManager
from database import DatabaseManager

@responses.activate
def test_fetch_historical_weather_integration(db_manager):
    # Prepare Open-Meteo API response JSON
    lat, lon = 45.0, -73.0
    timestamp = "2023-01-01T08:00:00Z"
    
    weather_json = {
        "hourly": {
            "time": ["2023-01-01T00:00", "2023-01-01T01:00", "2023-01-01T08:00"],
            "temperature_2m": [0.0] * 24,
            "wind_speed_10m": [0.0] * 24,
            "wind_direction_10m": [0.0] * 24
        }
    }
    # Set values for the 8th hour
    weather_json["hourly"]["temperature_2m"][8] = 15.5
    weather_json["hourly"]["wind_speed_10m"][8] = 5.2
    weather_json["hourly"]["wind_direction_10m"][8] = 180
    
    responses.add(
        responses.GET,
        "https://archive-api.open-meteo.com/v1/archive",
        json=weather_json,
        status=200
    )

    wm = WeatherManager(db_path=db_manager.db_path)
    
    # ACT
    res = wm.fetch_historical_weather(lat, lon, timestamp)
    
    # ASSERT
    assert res["temperature"] == 15.5
    assert res["wind_speed"] == 5.2
    assert res["wind_direction"] == 180
    
    # Verify it's cached in DB
    with db_manager.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM weather_cache")
        rows = cursor.fetchall()
        assert len(rows) == 1
        assert rows[0][1] == round(lat, 4)
        assert rows[0][2] == round(lon, 4)
        assert rows[0][3] == timestamp
        assert rows[0][4] == 5.2

@responses.activate
def test_backfill_weather_integration(db_manager):
    # Setup: Insert an activity and an effort without weather
    with db_manager.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO activities (activity_id, start_latlng)
            VALUES (123, 'root=[45.0, -73.0]')
        """)
        cursor.execute("""
            INSERT INTO segment_efforts (effort_id, activity_id, start_date)
            VALUES (456, 123, '2023-01-01T08:00:00Z')
        """)
        conn.commit()

    # Mock Open-Meteo response
    weather_json = {
        "hourly": {
            "temperature_2m": [10.0] * 24,
            "wind_speed_10m": [3.0] * 24,
            "wind_direction_10m": [90] * 24
        }
    }
    responses.add(
        responses.GET,
        "https://archive-api.open-meteo.com/v1/archive",
        json=weather_json,
        status=200
    )

    wm = WeatherManager(db_path=db_manager.db_path)
    
    # ACT
    wm.backfill_weather()
    
    # ASSERT
    with db_manager.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT wind_speed, wind_direction, temperature FROM segment_efforts WHERE effort_id = 456")
        row = cursor.fetchone()
        assert row[0] == 3.0
        assert row[1] == 90
        assert row[2] == 10.0
