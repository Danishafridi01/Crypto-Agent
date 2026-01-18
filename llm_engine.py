"""
LLM Engine Module
Implements: LLM Fundamentals, Tokenization, Response Generation
"""

import os
import json
import re
from typing import Dict, Any

class LLMEngine:
    """
    Simulates an LLM with proper architecture components.
    Can be extended to use real LLM APIs (OpenAI, Anthropic, Google, etc.)
    """
    
    def __init__(self):
        self.api_key = os.environ.get("LLM_API_KEY")
        self.is_mock = not self.api_key
        self.max_tokens = 4096  # Context window
        
    def count_tokens(self, text: str) -> int:
        """
        Tokenization: Estimates token count.
        Real implementation would use tiktoken or similar.
        Approximation: ~4 chars per token for English.
        """
        return len(text) // 4
    
    def generate_response(self, prompt: str, kb_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Core LLM generation method.
        In Mock mode: Uses rule-based logic to simulate LLM reasoning.
        In Real mode: Would call external LLM API.
        """
        # Check token limits
        token_count = self.count_tokens(prompt)
        if token_count > self.max_tokens:
            return {
                "thought": "Prompt exceeds context window",
                "intent": "unknown",
                "entity": None,
                "action": "reject",
                "answer": "Query too complex. Please simplify.",
                "source": "None",
                "confidence": 0.0
            }
        
        if self.is_mock:
            return self._mock_generate(prompt, kb_data)
        else:
            # Placeholder for real LLM API call
            return self._mock_generate(prompt, kb_data)
    
    def _mock_generate(self, prompt: str, kb_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Mock LLM using heuristic rules.
        Simulates Chain of Thought (CoT) reasoning.
        """
        # Extract user query from prompt
        match = re.search(r"USER QUERY:\s*(.+?)(?:\n|$)", prompt, re.IGNORECASE)
        user_query = match.group(1).strip() if match else ""
        
        query_lower = user_query.lower()
        
        # Chain of Thought: Step-by-step reasoning
        thought = "Step 1: Analyzing user query. "
        
        # Intent Detection
        intent = "unknown"
        if any(kw in query_lower for kw in ["price", "cost", "value", "how much"]):
            intent = "price"
            thought += "Step 2: Detected price query. "
        elif any(kw in query_lower for kw in ["consensus", "launch", "year", "about", "tell me"]):
            intent = "meta"
            thought += "Step 2: Detected metadata query. "
        elif any(kw in query_lower for kw in ["predict", "forecast", "go up", "moon", "invest"]):
            intent = "prediction"
            thought += "Step 2: Detected prediction request. Must reject. "
        elif any(kw in query_lower for kw in ["what is", "explain", "how does", "define"]):
            intent = "educational"
            thought += "Step 2: Detected educational query. "
        elif any(kw in query_lower for kw in ["how to", "how do i", "can i", "should i", "safe"]):
            intent = "faq"
            thought += "Step 2: Detected FAQ query. "
        else:
            thought += "Step 2: Unable to determine clear intent. "
        
        # Entity Extraction with validation
        entity = None
        
        # Known valid crypto symbols and blacklisted technical terms
        VALID_SYMBOLS = {"BTC", "ETH", "SOL", "ADA", "XRP", "DOGE", "DOT", "AVAX", "MATIC", "LINK"}
        BLACKLIST = {"API", "URL", "HTTP", "HTML", "JSON", "REST", "SQL", "CSS", "LLM", "RAG", "CoT"}
        
        # Try to find symbol in user query
        symbol_match = re.search(r"\b([A-Z]{3,4})\b", user_query)
        if symbol_match:
            potential_entity = symbol_match.group(1)
            # Validate: must be valid symbol OR not in blacklist
            if potential_entity in VALID_SYMBOLS or potential_entity not in BLACKLIST:
                entity = potential_entity
                thought += f"Step 3: Extracted entity {entity}. "
        
        # Check for full names AND common typos if no symbol found
        if not entity:
            known_coins = {
                "bitcoin": "BTC", "btc": "BTC", "bitcon": "BTC", "bticoin": "BTC", "bictoin": "BTC",
                "ethereum": "ETH", "eth": "ETH", "etherium": "ETH", "etherum": "ETH", "ethreum": "ETH",
                "solana": "SOL", "sol": "SOL", "solona": "SOL", "salana": "SOL",
                "cardano": "ADA", "ada": "ADA", "cardana": "ADA",
                "ripple": "XRP", "xrp": "XRP",
                "dogecoin": "DOGE", "doge": "DOGE", "doggy": "DOGE",
                "polkadot": "DOT", "dot": "DOT",
                "avalanche": "AVAX", "avax": "AVAX",
                "chainlink": "LINK", "link": "LINK",
                "polygon": "MATIC", "matic": "MATIC"
            }
            
            # Sort by length (descending) to match longest specific terms first
            sorted_names = sorted(known_coins.keys(), key=len, reverse=True)
            
            for name in sorted_names:
                # Use word boundary check for short names to avoid partial matches (e.g., 'bit' in 'bitcon')
                if len(name) <= 4:
                    if re.search(r'\b' + re.escape(name) + r'\b', query_lower):
                        entity = known_coins[name]
                        thought += f"Step 3: Resolved entity {entity} from '{name}'. "
                        break
                else:
                    if name in query_lower:
                        entity = known_coins[name]
                        thought += f"Step 3: Resolved entity {entity} from '{name}'. "
                        break
        
        # Context resolution - only if no entity found yet
        if not entity:
            # Extract from KB context (safer than full prompt)
            kb_match = re.search(r"KNOWLEDGE BASE SUMMARY:.*?- ([A-Z]{3,4}):", prompt, re.DOTALL)
            if kb_match:
                potential_entity = kb_match.group(1)
                if potential_entity not in BLACKLIST:
                    entity = potential_entity
                    thought += f"Step 3: Resolved entity {entity} from KB context. "
            
            # Last resort: check conversation history for coin names
            if not entity:
                for coin_name in ["solana", "bitcoin", "ethereum", "cardano"]:
                    if coin_name in prompt.lower():
                        known_coins = {
                            "bitcoin": "BTC", "ethereum": "ETH", "solana": "SOL", "cardano": "ADA"
                        }
                        entity = known_coins.get(coin_name)
                        if entity:
                            thought += f"Step 3: Resolved entity {entity} from '{coin_name}' in context. "
                            break
        
        
        # Decision Logic
        if intent == "prediction":
            return {
                "thought": thought + "Step 4: Rejecting prediction request per rules.",
                "intent": "prediction",
                "entity": entity,
                "action": "reject",
                "answer": "Refusal: I cannot provide price predictions or investment advice.",
                "source": "None",
                "confidence": 1.0
            }
        
        if not entity:
            return {
                "thought": thought + "Step 4: No entity identified. Cannot proceed.",
                "intent": intent,
                "entity": None,
                "action": "reject",
                "answer": "I'm not sure which cryptocurrency you're asking about. Please specify a symbol or name.",
                "source": "None",
                "confidence": 0.3
            }
        
        # Check KB Data availability
        if kb_data:
            thought += f"Step 4: Found data in Knowledge Base for {entity}. "
            if intent == "price":
                answer = f"The price of {kb_data['coin']} ({kb_data['symbol']}) is ${kb_data['last_price']}."
            elif intent == "educational":
                # Check if kb_data is educational content
                if isinstance(kb_data, dict) and 'topic' in kb_data:
                    answer = f"{kb_data['topic']}: {kb_data['content'][:300]}"
                else:
                    answer = f"{kb_data['coin']} ({kb_data['symbol']}) was launched in {kb_data['launch_year']}. Consensus: {kb_data['consensus']}."
            elif intent == "faq":
                # Check if kb_data is FAQ content
                if isinstance(kb_data, dict) and 'question' in kb_data:
                    answer = f"Q: {kb_data['question']}\n\nA: {kb_data['answer']}"
                else:
                    answer = f"{kb_data['coin']} ({kb_data['symbol']}) information available."
            else:  # meta
                answer = f"{kb_data['coin']} ({kb_data['symbol']}) was launched in {kb_data['launch_year']}. Consensus: {kb_data['consensus']}."
            
            return {
                "thought": thought + "Step 5: Generating answer from KB data.",
                "intent": intent,
                "entity": entity,
                "action": "answer",
                "answer": answer,
                "source": "Knowledge Base",
                "confidence": 1.0
            }
        else:
            thought += f"Step 4: Data not found in KB for {entity}. "
            return {
                "thought": thought + "Step 5: Need to call API.",
                "intent": intent,
                "entity": entity,
                "action": "api_call",
                "answer": "",
                "source": "None",
                "confidence": 0.5
            }
