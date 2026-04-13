import pytest
import responses
import json
from datetime import datetime
from unittest.mock import MagicMock, patch
from sync import SyncManager
from auth import TokenManager
from database import DatabaseManager

@pytest.fixture
def mock_token_manager():
    """Mock TokenManager to avoid real file/API access."""
    mock = MagicMock(spec=TokenManager)
    mock.client = MagicMock()
    # Mock refresh_tokens_if_needed to do nothing
    mock.refresh_tokens_if_needed.return_value = None
    return mock

@responses.activate
def test_fetch_activities_integration(db_manager, mock_token_manager):
    # Prepare Strava API response JSON
    activity_json = [
        {
            "id": 123456789,
            "name": "Morning Ride",
            "start_date": "2023-01-01T08:00:00Z",
            "distance": 10000.0,  # 10km > 8046m
            "moving_time": 1800,
            "elapsed_time": 1900,
            "total_elevation_gain": 100.0,
            "average_heartrate": 140.0,
            "max_heartrate": 170.0,
            "average_cadence": 85.0,
            "type": "Ride",
            "start_latlng": [45.0, -73.0],
            "end_latlng": [45.1, -73.1],
            "map": {
                "summary_polyline": "abc"
            }
        }
    ]
    
    responses.add(
        responses.GET,
        "https://www.strava.com/api/v3/athlete/activities",
        json=activity_json,
        status=200
    )

    from stravalib.client import Client
    real_client = Client()
    real_client.access_token = "fake_token"
    mock_token_manager.client = real_client
    
    sync_manager = SyncManager(mock_token_manager, db_manager)
    sync_manager.fetch_activities(limit_days=30)
    
    with db_manager.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM activities")
        rows = cursor.fetchall()
        
        assert len(rows) == 1
        assert rows[0][0] == 123456789
        assert rows[0][1] == "Morning Ride"

@responses.activate
def test_fetch_segment_efforts_integration(db_manager, mock_token_manager):
    activity_id = 123456789
    
    # Prepare Activity Details response with segment efforts
    activity_details_json = {
        "id": activity_id,
        "name": "Morning Ride",
        "segment_efforts": [
            {
                "id": 987654321,
                "start_date": "2023-01-01T08:10:00Z",
                "elapsed_time": 300,
                "moving_time": 300,
                "average_cadence": 90.0,
                "average_heartrate": 150.0,
                "max_heartrate": 160.0,
                "segment": {
                    "id": 11111,
                    "name": "Test Climb",
                    "distance": 2000.0,
                    "average_grade": 5.0, # > 3.0
                    "maximum_grade": 8.0,
                    "elevation_high": 200.0,
                    "elevation_low": 100.0,
                    "climb_category": 1,
                    "city": "Test City",
                    "state": "Test State"
                }
            }
        ]
    }
    
    responses.add(
        responses.GET,
        f"https://www.strava.com/api/v3/activities/{activity_id}",
        json=activity_details_json,
        status=200
    )

    from stravalib.client import Client
    real_client = Client()
    real_client.access_token = "fake_token"
    mock_token_manager.client = real_client
    
    sync_manager = SyncManager(mock_token_manager, db_manager)
    sync_manager.fetch_segment_efforts(activity_id)
    
    with db_manager.get_connection() as conn:
        cursor = conn.cursor()
        
        # Verify segment was inserted
        cursor.execute("SELECT * FROM segments")
        segments = cursor.fetchall()
        assert len(segments) == 1
        assert segments[0][0] == 11111
        assert segments[0][1] == "Test Climb"
        
        # Verify effort was inserted
        cursor.execute("SELECT * FROM segment_efforts")
        efforts = cursor.fetchall()
        assert len(efforts) == 1
        assert efforts[0][0] == 987654321
        assert efforts[0][1] == 11111
        assert efforts[0][2] == activity_id

@responses.activate
def test_sync_all_integration(db_manager, mock_token_manager):
    # This test will combine both and verify sync_all logic
    # Mock activities list
    activity_json = [
        {
            "id": 123456789,
            "name": "Morning Ride",
            "start_date": "2023-01-01T08:00:00Z",
            "distance": 10000.0,
            "moving_time": 1800,
            "elapsed_time": 1900,
            "total_elevation_gain": 100.0,
            "type": "Ride",
            "map": {"summary_polyline": "abc"}
        }
    ]
    responses.add(
        responses.GET,
        "https://www.strava.com/api/v3/athlete/activities",
        json=activity_json,
        status=200
    )
    
    # Mock activity details for the activity found
    activity_details_json = {
        "id": 123456789,
        "name": "Morning Ride",
        "segment_efforts": [
            {
                "id": 987654321,
                "start_date": "2023-01-01T08:10:00Z",
                "elapsed_time": 300,
                "moving_time": 300,
                "segment": {
                    "id": 11111,
                    "name": "Test Climb",
                    "distance": 2000.0,
                    "average_grade": 5.0,
                    "maximum_grade": 8.0,
                    "elevation_high": 200.0,
                    "elevation_low": 100.0,
                    "climb_category": 1,
                    "city": "Test City",
                    "state": "Test State"
                }
            }
        ]
    }
    responses.add(
        responses.GET,
        "https://www.strava.com/api/v3/activities/123456789",
        json=activity_details_json,
        status=200
    )

    from stravalib.client import Client
    real_client = Client()
    real_client.access_token = "fake_token"
    mock_token_manager.client = real_client
    
    sync_manager = SyncManager(mock_token_manager, db_manager)
    
    # We patch time.sleep to speed up the test
    with patch("time.sleep", return_value=None):
        sync_manager.sync_all()
    
    # Verify everything is in the DB
    with db_manager.get_connection() as conn:
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM activities")
        assert cursor.fetchone()[0] == 1
        
        cursor.execute("SELECT COUNT(*) FROM segments")
        assert cursor.fetchone()[0] == 1
        
        cursor.execute("SELECT COUNT(*) FROM segment_efforts")
        assert cursor.fetchone()[0] == 1
