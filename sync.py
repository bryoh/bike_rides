import time
from datetime import datetime, timedelta
from auth import TokenManager
from database import DatabaseManager

class SyncManager:
    def __init__(self, token_manager: TokenManager, db_manager: DatabaseManager):
        self.token_manager = token_manager
        self.db_manager = db_manager
        self.token_manager.refresh_tokens_if_needed()
        self.client = self.token_manager.client

    def fetch_activities(self, limit_days: int = 3 * 365):
        after_date = datetime.now() - timedelta(days=limit_days)
        print(f"Fetching activities since {after_date}...")
        
        activities = self.client.get_activities(after=after_date)
        
        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            for activity in activities:
                # Filtering: Road rides > 5 miles (approx 8046 meters)
                if activity.type not in ["Ride", "VirtualRide"]:
                    continue
                
                distance = activity.distance if activity.distance is not None else 0.0
                if float(distance) < 8046:
                    continue
                
                print(f"Processing Activity: {activity.name} ({activity.start_date})")
                
                start_date_iso = activity.start_date.isoformat() if activity.start_date else ""
                moving_time = float(activity.moving_time) if activity.moving_time is not None else 0.0
                elapsed_time = float(activity.elapsed_time) if activity.elapsed_time is not None else 0.0
                total_elevation_gain = float(activity.total_elevation_gain) if activity.total_elevation_gain is not None else 0.0

                cursor.execute("""
                    INSERT OR REPLACE INTO activities (
                        activity_id, name, start_date, distance, moving_time, elapsed_time,
                        total_elevation_gain, average_heartrate, max_heartrate, 
                        average_cadence, type, start_latlng, end_latlng, map_polyline
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    activity.id, activity.name, start_date_iso,
                    float(distance), moving_time, elapsed_time, total_elevation_gain,
                    activity.average_heartrate if hasattr(activity, 'average_heartrate') else None,
                    activity.max_heartrate if hasattr(activity, 'max_heartrate') else None,
                    activity.average_cadence if hasattr(activity, 'average_cadence') else None,
                    str(activity.type),
                    str(activity.start_latlng) if activity.start_latlng else None,
                    str(activity.end_latlng) if activity.end_latlng else None,
                    activity.map.summary_polyline if activity.map and hasattr(activity.map, 'summary_polyline') else None
                ))
            conn.commit()

    def fetch_segment_efforts(self, activity_id: int):
        print(f"Fetching segment efforts for activity {activity_id}...")
        activity_details = self.client.get_activity(activity_id, include_all_efforts=True)
        
        if not activity_details.segment_efforts:
            return

        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            for effort in activity_details.segment_efforts:
                segment = effort.segment
                if not segment:
                    continue
                
                # We prioritize climbs (grade > 3%)
                avg_grade = segment.average_grade
                if avg_grade is None or avg_grade < 3.0:
                    continue
                
                # Store Segment Details
                cursor.execute("""
                    INSERT OR REPLACE INTO segments (
                        segment_id, name, distance, average_grade, maximum_grade,
                        elevation_high, elevation_low, climb_category, city, state
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    segment.id, segment.name, float(segment.distance) if segment.distance is not None else 0.0,
                    segment.average_grade, segment.maximum_grade,
                    segment.elevation_high, segment.elevation_low,
                    segment.climb_category, segment.city, segment.state
                ))
                
                # Store Effort Details
                start_date_iso = effort.start_date.isoformat() if effort.start_date else ""
                moving_time = float(effort.moving_time) if effort.moving_time is not None else 0.0
                elapsed_time = float(effort.elapsed_time) if effort.elapsed_time is not None else 0.0

                cursor.execute("""
                    INSERT OR REPLACE INTO segment_efforts (
                        effort_id, segment_id, activity_id, start_date,
                        elapsed_time, moving_time, average_cadence, 
                        average_heartrate, max_heartrate
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    effort.id, segment.id, activity_id, start_date_iso,
                    elapsed_time, moving_time,
                    effort.average_cadence if hasattr(effort, 'average_cadence') else None,
                    effort.average_heartrate if hasattr(effort, 'average_heartrate') else None,
                    effort.max_heartrate if hasattr(effort, 'max_heartrate') else None
                ))
            conn.commit()

    def sync_all(self):
        # 1. Fetch all activity headers
        self.fetch_activities()
        
        # 2. Identify activities missing segment efforts
        with self.db_manager.get_connection() as conn:
            cursor = conn.cursor()
            # Fetch activities that are NOT in segment_efforts
            cursor.execute("""
                SELECT activity_id FROM activities 
                WHERE activity_id NOT IN (SELECT DISTINCT activity_id FROM segment_efforts)
            """)
            activity_ids = [row[0] for row in cursor.fetchall()]
        
        print(f"Found {len(activity_ids)} activities requiring effort sync. Syncing next 10...")
        for aid in activity_ids[:10]:
            try:
                self.fetch_segment_efforts(aid)
                # Respect rate limits: roughly 1 request every few seconds to be safe
                time.sleep(2) 
            except Exception as e:
                print(f"Failed to fetch efforts for activity {aid}: {e}")
                if "Rate Limit Exceeded" in str(e):
                    print("Rate limit hit! Stopping sync.")
                    break

if __name__ == "__main__":
    t_manager = TokenManager()
    db_manager = DatabaseManager()
    sync_manager = SyncManager(t_manager, db_manager)
    sync_manager.sync_all()
