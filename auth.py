import os
import json
import time
from typing import Dict, Any, Optional
from stravalib.client import Client
from dotenv import load_dotenv

class TokenManager:
    def __init__(self, token_path: str = "tokens.json"):
        load_dotenv()
        self.client_id = os.getenv("STRAVA_CLIENT_ID")
        self.client_secret = os.getenv("STRAVA_CLIENT_SECRET")
        self.redirect_uri = os.getenv("STRAVA_REDIRECT_URI", "http://localhost:8282")
        self.token_path = token_path
        self.client = Client()

    def load_tokens(self) -> Optional[Dict[str, Any]]:
        if os.path.exists(self.token_path):
            with open(self.token_path, "r") as f:
                return json.load(f)
        return None

    def save_tokens(self, tokens: Dict[str, Any]):
        with open(self.token_path, "w") as f:
            json.dump(tokens, f)

    def refresh_tokens_if_needed(self):
        tokens = self.load_tokens()
        if not tokens:
            raise ValueError("No tokens found. Run initial authentication first.")

        if time.time() > tokens["expires_at"] - 600:  # Refresh 10 mins early
            print("Refreshing Strava tokens...")
            new_tokens = self.client.refresh_access_token(
                client_id=self.client_id,
                client_secret=self.client_secret,
                refresh_token=tokens["refresh_token"]
            )
            self.save_tokens(new_tokens)
            self.client.access_token = new_tokens["access_token"]
            self.client.refresh_token = new_tokens["refresh_token"]
        else:
            self.client.access_token = tokens["access_token"]
            self.client.refresh_token = tokens["refresh_token"]

    def perform_initial_auth(self):
        if not self.client_id or not self.client_secret:
            raise ValueError("STRAVA_CLIENT_ID and STRAVA_CLIENT_SECRET must be set in .env")

        authorize_url = self.client.authorization_url(
            client_id=self.client_id,
            redirect_uri=self.redirect_uri,
            scope=["read_all", "activity:read_all"]
        )
        print(f"1. Open this URL in your browser: {authorize_url}")
        print("2. Authorize the application.")
        print("3. Copy the 'code' parameter from the URL you are redirected to.")
        
        code = input("Enter the authorization code: ").strip()
        
        token_response = self.client.exchange_code_for_token(
            client_id=self.client_id,
            client_secret=self.client_secret,
            code=code
        )
        self.save_tokens(token_response)
        print(f"Successfully authenticated and saved tokens to {self.token_path}")

if __name__ == "__main__":
    manager = TokenManager()
    try:
        if not manager.load_tokens():
            manager.perform_initial_auth()
        else:
            manager.refresh_tokens_if_needed()
            print("Tokens are valid and ready to use.")
    except Exception as e:
        print(f"Authentication failed: {e}")
