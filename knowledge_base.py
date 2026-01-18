import json
import os
from typing import Optional, Dict, Any, List
from utils import get_current_time_iso, is_timestamp_stale

class KnowledgeBase:
    def __init__(self, kb_path: str = "data/kb.json"):
        self.kb_path = kb_path
        self._load_kb()

    def _load_kb(self):
        if not os.path.exists(self.kb_path):
            self.data = []
            self._save_kb() # Create empty if not exists
        else:
            try:
                with open(self.kb_path, 'r') as f:
                    self.data = json.load(f)
            except json.JSONDecodeError:
                self.data = []

    def _save_kb(self):
        with open(self.kb_path, 'w') as f:
            json.dump(self.data, f, indent=2)

    def get_coin_data(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Searches for a coin by symbol (case-insensitive)."""
        symbol = symbol.upper()
        for record in self.data:
            if record.get("symbol") == symbol:
                return record
        return None

    def update_coin_data(self, symbol: str, new_data: Dict[str, Any]):
        """Updates or adds coin data."""
        symbol = symbol.upper()
        found = False
        for i, record in enumerate(self.data):
            if record.get("symbol") == symbol:
                self.data[i].update(new_data)
                found = True
                break
        
        if not found:
            # unique checks can be added here, assumes new_data has necessary fields
            new_data['symbol'] = symbol 
            self.data.append(new_data)
        
        self._save_kb()

    def is_data_fresh(self, symbol: str, minutes: int = 5) -> bool:
        """Checks if price data for a symbol is fresh."""
        record = self.get_coin_data(symbol)
        if not record:
            return False
            
        timestamp = record.get("price_timestamp")
        if not timestamp:
            return False
            
        return not is_timestamp_stale(timestamp, minutes)
