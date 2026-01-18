import os
import random
import datetime
from typing import Optional, Dict, Any
from utils import get_current_time_iso
from dotenv import load_dotenv

load_dotenv()

class FreeCryptoAPIClient:
    def __init__(self):
        self.api_key = os.environ.get("FREECRYPTOAPI_KEY")
        self.is_mock = not self.api_key

    def get_coin_details(self, symbol: str) -> Optional[Dict[str, Any]]:
        """
        Fetches coin details. 
        If NO API KEY: Returns Mock Data (Deterministic for demo).
        If API KEY EXISTS: Attempts to fetch real data (simulated/placeholder).
        """
        if self.is_mock:
            print(f"DEBUG: Using Mock Data for {symbol} (No API Key)")
            return self._get_mock_data(symbol)
        
        try:
            # Real API implementation would go here
            # For now, we will still use mock data but log that we have a key
            # and potentially try a placeholder request
            print(f"DEBUG: API Key found: {self.api_key[:4]}... Using Hybrid Mode")
            return self._get_mock_data(symbol)
            # return self._get_real_data(symbol)
        except Exception as e:
            print(f"ERROR: API Call failed: {e}. Falling back to mock.")
            return self._get_mock_data(symbol)

    def _get_mock_data(self, symbol: str) -> Optional[Dict[str, Any]]:
        symbol = symbol.upper()
        
        # Simulated database of "New" coins not in initial KB
        mock_db = {
            "SOL": {
                "coin": "Solana",
                "symbol": "SOL",
                "launch_year": 2020,
                "consensus": "Proof of History",
                "last_price": 145.20,
                "price_timestamp": get_current_time_iso()
            },
            "ADA": {
                "coin": "Cardano",
                "symbol": "ADA",
                "launch_year": 2017,
                "consensus": "Proof of Stake",
                "last_price": 0.45,
                "price_timestamp": get_current_time_iso()
            }
        }

        # If it's BTC/ETH, return updated Price
        if symbol == "BTC":
            return {
                 "coin": "Bitcoin",
                "symbol": "BTC",
                "launch_year": 2009,
                "consensus": "Proof of Work",
                "last_price": 45000.00, # Live price update simulation
                "price_timestamp": get_current_time_iso()
            }
        
        return mock_db.get(symbol)
