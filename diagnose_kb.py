from kb_enhanced import KnowledgeBaseEnhanced
from agent import CryptoAgent
import json
import os

def diagnose():
    print("--- 1. Checking File Structure ---")
    if os.path.exists("data/crypto_kb.json"):
        with open("data/crypto_kb.json", "r") as f:
            content = json.load(f)
            print(f"File keys: {list(content.keys())}")
            if "coins" in content:
                print(f"Coin count in JSON: {len(content['coins'])}")
                print(f"Sample coin: {content['coins'][0].get('symbol')}")
            else:
                print("CRITICAL: 'coins' key missing in JSON!")
    else:
        print("CRITICAL: data/crypto_kb.json not found!")

    print("\n--- 2. Checking KB Loading ---")
    kb = KnowledgeBaseEnhanced()
    print(f"KB.crypto_data type: {type(kb.crypto_data)}")
    print(f"KB.crypto_data length: {len(kb.crypto_data)}")
    
    btc = kb.get_coin_data("BTC")
    if btc:
        print(f"Successfully loaded BTC: {btc['last_price']} (Timestamp: {btc['price_timestamp']})")
        print(f"Is BTC fresh? {kb.is_data_fresh('BTC')}")
    else:
        print("Failed to look up BTC in KB object.")

    print("\n--- 3. Checking Agent Retrieval Logic ---")
    agent = CryptoAgent()
    
    # Simulate the failing scenario?
    # User query: "information" (implied context context)
    # But let's test a direct query first
    print("Query: 'What is the price of Bitcoin?'")
    kb_data = agent._try_get_kb_data("What is the price of Bitcoin?")
    if kb_data:
        print(f"Agent found KB data directly: {kb_data['symbol']}")
    else:
        print("Agent failed to find KB data for direct query.")

if __name__ == "__main__":
    diagnose()
