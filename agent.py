"""
Crypto Agent - LLM-Powered Version
Implements: RAG, Context Awareness, Prompt Engineering
"""

from typing import Dict, Any, Tuple
from kb_enhanced import KnowledgeBaseEnhanced
from api_client import FreeCryptoAPIClient
from memory import ConversationMemory
from llm_engine import LLMEngine
from prompts import build_prompt
from utils import get_current_time_iso

class CryptoAgent:
    def __init__(self):
        self.kb = KnowledgeBaseEnhanced()
        self.api = FreeCryptoAPIClient()
        self.memory = ConversationMemory()
        self.llm = LLMEngine()  # LLM Engine
        
    def process_query(self, user_query: str) -> str:
        """
        Main query processing pipeline with LLM integration.
        
        Flow:
        1. Build context (KB summary + conversation history)
        2. Check for FAQ/Educational queries (direct semantic search)
        3. Construct full prompt with System Prompt + Tools + Few-Shot
        4. Generate LLM response (with Chain of Thought)
        5. Execute action (answer/api_call/reject)
        6. Update memory
        """
        self.memory.add_turn("user", user_query)
        
        query_lower = user_query.lower()
        
        # Handle greetings and simple conversational queries
        greetings = ["hello", "hi", "hey", "greetings", "good morning", "good afternoon", "good evening"]
        simple_queries = ["thanks", "thank you", "ok", "okay", "yes", "no", "bye", "goodbye"]
        
        if any(greeting in query_lower for greeting in greetings):
            response = "Hello! I'm your crypto assistant. I can help you with:\n\n• Cryptocurrency prices and information\n• Educational content about blockchain, consensus mechanisms, DeFi, NFTs, etc.\n• FAQs about security, wallets, trading, and more\n\nWhat would you like to know?"
            self.memory.add_turn("agent", response)
            return response
        
        if any(simple in query_lower for simple in simple_queries):
            responses = {
                "thanks": "You're welcome! Let me know if you have any other questions.",
                "thank you": "You're welcome! Feel free to ask anything else.",
                "ok": "Great! Anything else I can help you with?",
                "okay": "Alright! Let me know if you need anything else.",
                "bye": "Goodbye! Come back anytime you need crypto information.",
                "goodbye": "Goodbye! Have a great day!"
            }
            for key, resp in responses.items():
                if key in query_lower:
                    self.memory.add_turn("agent", resp)
                    return resp
        
        # Handle comparison/ranking queries
        comparison_keywords = ["lowest price", "highest price", "cheapest", "most expensive", 
                              "largest market cap", "smallest market cap", "compare", "comparison",
                              "which has the lowest", "which has the highest", "which one"]
        
        if any(kw in query_lower for kw in comparison_keywords):
            response = self._handle_comparison_query(user_query)
            if response:
                self.memory.add_turn("agent", response)
                return response
        
        # Check for FAQ/Educational queries first (direct handling via semantic search)
        is_educational = any(kw in query_lower for kw in ["what is", "explain", "how does", "define", "tell me about"])
        is_faq = any(kw in query_lower for kw in ["how to", "how do i", "can i", "should i safe", "secure", "store", "wallet"])
        
        # Handle educational/FAQ queries directly
        if is_educational and any(kw in query_lower for kw in ["blockchain", "consensus", "defi", "nft", "proof", "mining", "staking", "smart contract"]):
            results = self.kb.semantic_search(user_query, source="edu", top_k=1)
            if results and results[0][1] > 0.1:  # Relevance threshold
                edu_data = results[0][0]["data"]
                response = f"{edu_data['topic']}\n\n{edu_data['content']}\n\nSource: Educational Resources\nConfidence: {results[0][1]:.2f}"
                self.memory.add_turn("agent", response)
                print(f"\n[Direct Educational Match] Score: {results[0][1]:.3f}")
                return response
        
        if is_faq:
            results = self.kb.semantic_search(user_query, source="faq", top_k=1)
            if results and results[0][1] > 0.1:  # Relevance threshold
                faq_data = results[0][0]["data"]
                response = f"Q: {faq_data['question']}\n\nA: {faq_data['answer']}\n\nSource: FAQ Database\nConfidence: {results[0][1]:.2f}"
                self.memory.add_turn("agent", response)
                print(f"\n[Direct FAQ Match] Score: {results[0][1]:.3f}")
                return response
        
        # --- RAG: Retrieval-Augmented Generation ---
        # Step 1: Pre-check KB for entity (for freshness check)
        kb_data = self._try_get_kb_data(user_query)
        
        # Step 2: Build KB Context with semantic search
        kb_summary = self._get_kb_summary(user_query)
        
        # Step 3: Get Conversation History
        history_text = self._format_history()
        
        # Step 4: Build Full Prompt
        full_prompt = build_prompt(user_query, kb_summary, history_text)
        
        # Log token usage (Educational: shows tokenization)
        token_count = self.llm.count_tokens(full_prompt)
        print(f"\n[Tokenization] Prompt size: {token_count} tokens")
        
        # Step 5: Check if KB data is fresh
        needs_refresh = False
        if kb_data:
            symbol = kb_data.get('symbol')
            if symbol and not self.kb.is_data_fresh(symbol):
                needs_refresh = True
                kb_data = None  # Treat as not found to trigger API
        
        # Step 6: Generate LLM Response (with CoT and KB context)
        llm_response = self.llm.generate_response(full_prompt, kb_data)
        
        # Display Chain of Thought (Educational)
        print(f"[Chain of Thought] {llm_response.get('thought', 'N/A')}")
        
        # Step 7: Execute based on LLM decision
        action = llm_response.get("action", "reject")
        intent = llm_response.get("intent", "unknown")
        entity = llm_response.get("entity")
        
        if action == "reject":
            response = llm_response.get("answer", "Unable to process query.")
            self.memory.add_turn("agent", response)
            return response
        
        if action == "api_call" or needs_refresh:
            # LLM determined we need API data OR data is stale
            response = self._handle_api_call(entity, intent)
            self.memory.add_turn("agent", response)
            return response
        
        if action == "answer":
            # LLM answered from KB
            answer = llm_response.get("answer", "")
            source = llm_response.get("source", "Unknown")
            confidence = llm_response.get("confidence", 0.0)
            
            final_response = f"{answer}\n\nSource: {source}\nConfidence: {confidence}"
            self.memory.add_turn("agent", final_response)
            return final_response
        
        # Fallback
        return "Unable to process query."
    
    def _try_get_kb_data(self, user_query: str) -> Dict[str, Any]:
        """
        Helper to extract entity and check KB before LLM call.
        Only uses context for explicit follow-up queries.
        """
        import re
        # Try symbol
        symbol_match = re.search(r"\b([A-Z]{3,4})\b", user_query)
        if symbol_match:
            return self.kb.get_coin_data(symbol_match.group(1))
        
        # Try names
        query_lower = user_query.lower()
        known_coins = {
            "bitcoin": "BTC", "ethereum": "ETH", "solana": "SOL", "cardano": "ADA",
            "ripple": "XRP", "polkadot": "DOT", "dogecoin": "DOGE", "avalanche": "AVAX",
            "chainlink": "LINK", "polygon": "MATIC"
        }
        for name, sym in known_coins.items():
            if name in query_lower:
                return self.kb.get_coin_data(sym)
        
        # Only try context for explicit follow-up queries
        follow_up_keywords = ["what about", "how about", "tell me more", "and that", "what's the", 
                              "whats the", "and the", "the price", "its price", "it's price"]
        is_follow_up = any(kw in query_lower for kw in follow_up_keywords)
        
        if is_follow_up:
            # Try context
            for msg in reversed(self.memory.get_history()):
                match = re.search(r"\b([A-Z]{3,4})\b", msg["content"])
                if match:
                    return self.kb.get_coin_data(match.group(1))
        
        return None
    
    def _get_kb_summary(self, user_query: str = "", intent: str = "unknown") -> str:
        """
        Enhanced RAG Component: Retrieves relevant KB data using semantic search.
        Aggregates context from multiple sources (crypto, FAQ, educational).
        """
        # Classify query type for better context routing
        query_type = self._classify_query_type(user_query, intent)
        
        # Get relevant context using semantic search
        context = self.kb.get_relevant_context(user_query, query_type)
        
        # Build comprehensive summary
        summary_parts = []
        
        # Add crypto context
        if context["crypto"]:
            summary_parts.append("**Relevant Cryptocurrencies:**")
            for coin in context["crypto"][:3]:
                summary_parts.append(
                    f"- {coin['symbol']}: {coin['coin']} - ${coin['last_price']} "
                    f"({coin['consensus']}, {coin.get('use_case', 'N/A')[:50]})"
                )
        
        # Add FAQ context
        if context["faq"]:
            faq = context["faq"][0]
            summary_parts.append(f"\n**Related FAQ:** {faq['question'][:100]}")
        
        # Add educational context
        if context["educational"]:
            edu = context["educational"][0]
            summary_parts.append(f"\n**Educational:** {edu['topic']} - {edu['content'][:150]}...")
        
        return "\n".join(summary_parts) if summary_parts else "No relevant data in KB."
    
    def _classify_query_type(self, query: str, intent: str) -> str:
        """
        Classify query to route to appropriate KB sections.
        """
        query_lower = query.lower()
        
        # Educational queries
        if any(kw in query_lower for kw in ["what is", "explain", "how does", "define", "tell me about"]):
            if any(kw in query_lower for kw in ["blockchain", "consensus", "defi", "nft", "proof", "mining", "staking"]):
                return "educational"
        
        # FAQ queries
        if any(kw in query_lower for kw in ["how to", "how do i", "can i", "should i", "safe", "secure", "store", "wallet"]):
            return "faq"
        
        # Price/meta queries
        if intent in ["price", "meta"]:
            return intent
        
        return "unknown"
    
    def _format_history(self) -> str:
        """
        Context Memory: Formats conversation history for prompt.
        """
        history = self.memory.get_history()
        if not history:
            return "No previous conversation."
        
        formatted = []
        for msg in history[-6:]:  # Last 3 turns (user + agent pairs)
            formatted.append(f"{msg['role'].capitalize()}: {msg['content'][:100]}")
        return "\n".join(formatted)
    
    def _handle_api_call(self, symbol: str, intent: str) -> str:
        """
        Tool Calling: Executes API call when LLM requests it.
        """
        api_data = self.api.get_coin_details(symbol)
        
        if not api_data:
            return "INSUFFICIENT DATA – Not found in Knowledge Base or API"
        
        # Update KB (Cache)
        self.kb.update_coin_data(symbol, api_data)
        
        # Format response
        if intent == "price":
            answer = f"The price of {api_data['coin']} ({api_data['symbol']}) is ${api_data['last_price']}."
        else:
            answer = f"{api_data['coin']} ({api_data['symbol']}) was launched in {api_data['launch_year']}. Consensus: {api_data['consensus']}."
        
        return f"{answer}\n\nSource: FreeCryptoAPI\nConfidence: 1.0"
    
    def _handle_comparison_query(self, user_query: str) -> str:
        """
        Handle comparison/ranking queries across all cryptocurrencies.
        Examples: "lowest price", "highest market cap", "cheapest", etc.
        Refreshes stale data from API before comparison.
        """
        query_lower = user_query.lower()
        
        # Get all crypto data
        all_cryptos = self.kb.crypto_data
        
        if not all_cryptos:
            return "No cryptocurrency data available in the knowledge base."
        
        # Refresh stale data from API for accurate comparison
        print(f"\n[Comparison Query] Checking data freshness...")
        refreshed_count = 0
        for crypto in all_cryptos:
            symbol = crypto.get('symbol')
            if symbol and not self.kb.is_data_fresh(symbol, minutes=5):
                # Data is stale, refresh from API
                api_data = self.api.get_coin_details(symbol)
                if api_data:
                    self.kb.update_coin_data(symbol, api_data)
                    refreshed_count += 1
        
        if refreshed_count > 0:
            print(f"[API Refresh] Updated {refreshed_count} cryptocurrencies from FreeCryptoAPI")
            # Reload data after updates
            all_cryptos = self.kb.crypto_data
        else:
            print(f"[Cache Hit] All data is fresh (< 5 min old)")
        
        # Determine what to compare
        if any(kw in query_lower for kw in ["lowest price", "cheapest", "least expensive"]):
            # Find lowest price
            sorted_cryptos = sorted(all_cryptos, key=lambda x: x.get('last_price', float('inf')))
            winner = sorted_cryptos[0]
            
            response = f"**Lowest Price Cryptocurrency:**\n\n"
            response += f"{winner['coin']} ({winner['symbol']}) has the lowest price at ${winner['last_price']}\n\n"
            response += f"**Top 5 Cheapest:**\n"
            for i, crypto in enumerate(sorted_cryptos[:5], 1):
                response += f"{i}. {crypto['symbol']}: ${crypto['last_price']}\n"
            
            source = "FreeCryptoAPI (Live)" if refreshed_count > 0 else "Knowledge Base (Cached)"
            return response + f"\nSource: {source}\nConfidence: 1.0"
        
        elif any(kw in query_lower for kw in ["highest price", "most expensive"]):
            # Find highest price
            sorted_cryptos = sorted(all_cryptos, key=lambda x: x.get('last_price', 0), reverse=True)
            winner = sorted_cryptos[0]
            
            response = f"**Highest Price Cryptocurrency:**\n\n"
            response += f"{winner['coin']} ({winner['symbol']}) has the highest price at ${winner['last_price']:,.2f}\n\n"
            response += f"**Top 5 Most Expensive:**\n"
            for i, crypto in enumerate(sorted_cryptos[:5], 1):
                response += f"{i}. {crypto['symbol']}: ${crypto['last_price']:,.2f}\n"
            
            source = "FreeCryptoAPI (Live)" if refreshed_count > 0 else "Knowledge Base (Cached)"
            return response + f"\nSource: {source}\nConfidence: 1.0"
        
        elif any(kw in query_lower for kw in ["largest market cap", "biggest market", "highest market cap"]):
            # Find largest market cap
            sorted_cryptos = sorted(all_cryptos, key=lambda x: x.get('market_cap', 0), reverse=True)
            winner = sorted_cryptos[0]
            
            response = f"**Largest Market Cap:**\n\n"
            response += f"{winner['coin']} ({winner['symbol']}) has the largest market cap at ${winner['market_cap']/1e9:.2f}B\n\n"
            response += f"**Top 5 by Market Cap:**\n"
            for i, crypto in enumerate(sorted_cryptos[:5], 1):
                market_cap = crypto.get('market_cap', 0)
                response += f"{i}. {crypto['symbol']}: ${market_cap/1e9:.2f}B\n"
            
            source = "FreeCryptoAPI (Live)" if refreshed_count > 0 else "Knowledge Base (Cached)"
            return response + f"\nSource: {source}\nConfidence: 1.0"
        
        elif any(kw in query_lower for kw in ["smallest market cap", "lowest market cap"]):
            # Find smallest market cap
            sorted_cryptos = sorted(all_cryptos, key=lambda x: x.get('market_cap', float('inf')))
            winner = sorted_cryptos[0]
            
            response = f"**Smallest Market Cap:**\n\n"
            response += f"{winner['coin']} ({winner['symbol']}) has the smallest market cap at ${winner['market_cap']/1e9:.2f}B\n\n"
            response += f"**Top 5 Smallest:**\n"
            for i, crypto in enumerate(sorted_cryptos[:5], 1):
                market_cap = crypto.get('market_cap', 0)
                response += f"{i}. {crypto['symbol']}: ${market_cap/1e9:.2f}B\n"
            
            source = "FreeCryptoAPI (Live)" if refreshed_count > 0 else "Knowledge Base (Cached)"
            return response + f"\nSource: {source}\nConfidence: 1.0"
        
        elif "compare" in query_lower or "comparison" in query_lower:
            # General comparison - show top 5 by price and market cap
            response = f"**Cryptocurrency Comparison:**\n\n"
            
            price_sorted = sorted(all_cryptos, key=lambda x: x.get('last_price', 0), reverse=True)
            response += f"**By Price (Top 5):**\n"
            for i, crypto in enumerate(price_sorted[:5], 1):
                response += f"{i}. {crypto['symbol']}: ${crypto['last_price']:,.2f}\n"
            
            response += f"\n**By Market Cap (Top 5):**\n"
            mcap_sorted = sorted(all_cryptos, key=lambda x: x.get('market_cap', 0), reverse=True)
            for i, crypto in enumerate(mcap_sorted[:5], 1):
                market_cap = crypto.get('market_cap', 0)
                response += f"{i}. {crypto['symbol']}: ${market_cap/1e9:.2f}B\n"
            
            source = "FreeCryptoAPI (Live)" if refreshed_count > 0 else "Knowledge Base (Cached)"
            return response + f"\nSource: {source}\nConfidence: 1.0"
        
        # Default: Show summary
        return f"I can compare cryptocurrencies by:\n• Lowest/Highest price\n• Largest/Smallest market cap\n• General comparison\n\nPlease specify what you'd like to compare!"

