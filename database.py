import sqlite3
import os

class DatabaseManager:
    def __init__(self, db_path: str = "cycling_data.db"):
        self.db_path = db_path
        self.init_db()

    def get_connection(self):
        return sqlite3.connect(self.db_path)

    def init_db(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Activities table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS activities (
                    activity_id INTEGER PRIMARY KEY,
                    name TEXT,
                    start_date TEXT,
                    distance REAL,
                    moving_time INTEGER,
                    elapsed_time INTEGER,
                    total_elevation_gain REAL,
                    average_heartrate REAL,
                    max_heartrate REAL,
                    average_cadence REAL,
                    type TEXT,
                    start_latlng TEXT,
                    end_latlng TEXT,
                    map_polyline TEXT
                )
            """)
            
            # Segments table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS segments (
                    segment_id INTEGER PRIMARY KEY,
                    name TEXT,
                    distance REAL,
                    average_grade REAL,
                    maximum_grade REAL,
                    elevation_high REAL,
                    elevation_low REAL,
                    climb_category INTEGER,
                    city TEXT,
                    state TEXT
                )
            """)
            
            # Migration check for activities
            cursor.execute("PRAGMA table_info(activities)")
            act_columns = [c[1] for c in cursor.fetchall()]
            if 'map_polyline' not in act_columns:
                cursor.execute("ALTER TABLE activities ADD COLUMN map_polyline TEXT")

            # Segment Efforts table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS segment_efforts (
                    effort_id INTEGER PRIMARY KEY,
                    segment_id INTEGER,
                    activity_id INTEGER,
                    start_date TEXT,
                    elapsed_time INTEGER,
                    moving_time INTEGER,
                    average_cadence REAL,
                    average_heartrate REAL,
                    max_heartrate REAL,
                    wind_speed REAL,
                    wind_direction REAL,
                    temperature REAL,
                    FOREIGN KEY (segment_id) REFERENCES segments(segment_id),
                    FOREIGN KEY (activity_id) REFERENCES activities(activity_id)
                )
            """)
            
            # Migration check for weather columns
            cursor.execute("PRAGMA table_info(segment_efforts)")
            columns = [c[1] for c in cursor.fetchall()]
            if 'wind_speed' not in columns:
                cursor.execute("ALTER TABLE segment_efforts ADD COLUMN wind_speed REAL")
                cursor.execute("ALTER TABLE segment_efforts ADD COLUMN wind_direction REAL")
                cursor.execute("ALTER TABLE segment_efforts ADD COLUMN temperature REAL")
            
            # Weather Cache table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS weather_cache (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    lat REAL,
                    lon REAL,
                    timestamp TEXT,
                    wind_speed REAL,
                    wind_direction REAL,
                    temperature REAL,
                    UNIQUE(lat, lon, timestamp)
                )
            """)
            
            conn.commit()
            print(f"Database initialized at {self.db_path}")

if __name__ == "__main__":
    db = DatabaseManager()
