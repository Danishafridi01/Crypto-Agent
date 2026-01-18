"""
Enhanced Knowledge Base Module
Implements: Semantic Search, Multi-Index, Caching, Advanced RAG
"""

import json
import os
import re
import math
from typing import Optional, Dict, Any, List, Tuple
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from utils import get_current_time_iso, is_timestamp_stale


class KnowledgeBaseEnhanced:
    """
    Enhanced Knowledge Base with semantic search, caching, and multi-source support.
    """
    
    def __init__(self, 
                 crypto_path: str = "data/crypto_kb.json",
                 faq_path: str = "data/kb_faq.json",
                 edu_path: str = "data/kb_educational.json"):
        """Initialize all knowledge base sources."""
        self.crypto_path = crypto_path
        self.faq_path = faq_path
        self.edu_path = edu_path
        
        # Load all KB sources
        loaded_crypto = self._load_json(crypto_path, [])
        
        # Handle new structure with metadata
        if isinstance(loaded_crypto, dict) and "coins" in loaded_crypto:
            self.crypto_data = loaded_crypto["coins"]
            self.metadata = loaded_crypto.get("kb_metadata", {})
        else:
            self.crypto_data = loaded_crypto
            self.metadata = {}
            
        self.faq_data = self._load_json(faq_path, [])
        self.edu_data = self._load_json(edu_path, [])
        
        # Build search indices
        self._build_indices()
        
        # Cache for frequently accessed data (TTL: 5 minutes)
        self.cache = {}
        self.cache_ttl = timedelta(minutes=5)
        
        # Statistics
        self.stats = {
            "queries": 0,
            "cache_hits": 0,
            "semantic_searches": 0
        }
    
    def _load_json(self, path: str, default: Any) -> Any:
        """Load JSON file with error handling."""
        if not os.path.exists(path):
            return default
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return default
    
    def _save_crypto_data(self):
        """Save crypto data back to file."""
        data_to_save = {
            "kb_metadata": self.metadata,
            "coins": self.crypto_data
        }
        # Update metadata timestamp
        data_to_save["kb_metadata"]["last_updated"] = get_current_time_iso()
        
        with open(self.crypto_path, 'w', encoding='utf-8') as f:
            json.dump(data_to_save, f, indent=2)
    
    def _build_indices(self):
        """Build TF-IDF indices for semantic search."""
        # Crypto index
        self.crypto_index = {}
        for coin in self.crypto_data:
            text = f"{coin['coin']} {coin['symbol']} {coin.get('use_case', '')} {coin.get('consensus', '')}"
            self.crypto_index[coin['symbol']] = self._tokenize(text.lower())
        
        # FAQ index
        self.faq_index = {}
        for faq in self.faq_data:
            text = f"{faq['question']} {faq['answer']} {' '.join(faq.get('keywords', []))}"
            self.faq_index[faq['id']] = self._tokenize(text.lower())
        
        # Educational index
        self.edu_index = {}
        for edu in self.edu_data:
            text = f"{edu['topic']} {edu['content']} {' '.join(edu.get('related_topics', []))}"
            self.edu_index[edu['id']] = self._tokenize(text.lower())
        
        # Calculate IDF (Inverse Document Frequency)
        self._calculate_idf()
    
    def _tokenize(self, text: str) -> List[str]:
        """Simple tokenization - split on whitespace and remove punctuation."""
        # Remove punctuation and split
        text = re.sub(r'[^\w\s]', ' ', text)
        tokens = text.lower().split()
        # Remove stop words
        stop_words = {'a', 'an', 'the', 'is', 'are', 'was', 'were', 'in', 'on', 'at', 'to', 'for', 'of', 'and', 'or'}
        return [t for t in tokens if t not in stop_words and len(t) > 2]
    
    def _calculate_idf(self):
        """Calculate IDF scores for all terms across all indices."""
        # Count document frequency for each term
        df = defaultdict(int)
        total_docs = 0
        
        # Combine all indices
        all_indices = [self.crypto_index, self.faq_index, self.edu_index]
        for index in all_indices:
            for tokens in index.values():
                unique_terms = set(tokens)
                for term in unique_terms:
                    df[term] += 1
                total_docs += 1
        
        # Calculate IDF
        self.idf = {}
        for term, freq in df.items():
            self.idf[term] = math.log(total_docs / (1 + freq))
    
    def _calculate_tfidf(self, tokens: List[str]) -> Dict[str, float]:
        """Calculate TF-IDF scores for a list of tokens."""
        # Calculate term frequency
        tf = Counter(tokens)
        total_terms = len(tokens)
        
        # Calculate TF-IDF
        tfidf = {}
        for term, count in tf.items():
            tf_score = count / total_terms
            idf_score = self.idf.get(term, 0)
            tfidf[term] = tf_score * idf_score
        
        return tfidf
    
    def _cosine_similarity(self, vec1: Dict[str, float], vec2: Dict[str, float]) -> float:
        """Calculate cosine similarity between two TF-IDF vectors."""
        # Get common terms
        common_terms = set(vec1.keys()) & set(vec2.keys())
        
        if not common_terms:
            return 0.0
        
        # Calculate dot product
        dot_product = sum(vec1[term] * vec2[term] for term in common_terms)
        
        # Calculate magnitudes
        mag1 = math.sqrt(sum(v ** 2 for v in vec1.values()))
        mag2 = math.sqrt(sum(v ** 2 for v in vec2.values()))
        
        if mag1 == 0 or mag2 == 0:
            return 0.0
        
        return dot_product / (mag1 * mag2)
    
    def semantic_search(self, query: str, source: str = "all", top_k: int = 3) -> List[Tuple[Any, float]]:
        """
        Perform semantic search using TF-IDF similarity.
        
        Args:
            query: Search query
            source: Which KB to search ("crypto", "faq", "edu", or "all")
            top_k: Number of top results to return
            
        Returns:
            List of (item, similarity_score) tuples
        """
        self.stats["semantic_searches"] += 1
        
        # Tokenize query
        query_tokens = self._tokenize(query.lower())
        query_tfidf = self._calculate_tfidf(query_tokens)
        
        results = []
        
        # Search crypto data
        if source in ["crypto", "all"]:
            for symbol, doc_tokens in self.crypto_index.items():
                doc_tfidf = self._calculate_tfidf(doc_tokens)
                similarity = self._cosine_similarity(query_tfidf, doc_tfidf)
                if similarity > 0:
                    coin = self.get_coin_data(symbol)
                    if coin:
                        results.append(({"type": "crypto", "data": coin}, similarity))
        
        # Search FAQ
        if source in ["faq", "all"]:
            for faq_id, doc_tokens in self.faq_index.items():
                doc_tfidf = self._calculate_tfidf(doc_tokens)
                similarity = self._cosine_similarity(query_tfidf, doc_tfidf)
                if similarity > 0:
                    faq = next((f for f in self.faq_data if f['id'] == faq_id), None)
                    if faq:
                        results.append(({"type": "faq", "data": faq}, similarity))
        
        # Search educational content
        if source in ["edu", "all"]:
            for edu_id, doc_tokens in self.edu_index.items():
                doc_tfidf = self._calculate_tfidf(doc_tokens)
                similarity = self._cosine_similarity(query_tfidf, doc_tfidf)
                if similarity > 0:
                    edu = next((e for e in self.edu_data if e['id'] == edu_id), None)
                    if edu:
                        results.append(({"type": "educational", "data": edu}, similarity))
        
        # Sort by similarity and return top k
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:top_k]
    
    def get_relevant_context(self, query: str, query_type: str = "unknown") -> Dict[str, Any]:
        """
        Get relevant context based on query and type.
        Smart context aggregation from multiple sources.
        """
        self.stats["queries"] += 1
        
        # Check cache
        cache_key = f"{query_type}:{query[:50]}"
        if cache_key in self.cache:
            cache_time, cached_data = self.cache[cache_key]
            if datetime.now() - cache_time < self.cache_ttl:
                self.stats["cache_hits"] += 1
                return cached_data
        
        context = {
            "crypto": [],
            "faq": [],
            "educational": [],
            "summary": ""
        }
        
        # Route based on query type
        if query_type in ["price", "meta", "unknown"]:
            # Crypto-focused query
            results = self.semantic_search(query, source="crypto", top_k=2)
            context["crypto"] = [r[0]["data"] for r in results]
            
            # Add relevant FAQ
            faq_results = self.semantic_search(query, source="faq", top_k=1)
            if faq_results:
                context["faq"] = [r[0]["data"] for r in faq_results]
        
        elif query_type == "educational":
            # Educational query
            results = self.semantic_search(query, source="edu", top_k=2)
            context["educational"] = [r[0]["data"] for r in results]
            
            # Add relevant FAQ
            faq_results = self.semantic_search(query, source="faq", top_k=1)
            if faq_results:
                context["faq"] = [r[0]["data"] for r in faq_results]
        
        elif query_type == "faq":
            # FAQ query
            results = self.semantic_search(query, source="faq", top_k=2)
            context["faq"] = [r[0]["data"] for r in results]
        
        else:
            # Multi-source search
            results = self.semantic_search(query, source="all", top_k=3)
            for item, score in results:
                item_type = item["type"]
                if item_type == "crypto":
                    context["crypto"].append(item["data"])
                elif item_type == "faq":
                    context["faq"].append(item["data"])
                elif item_type == "educational":
                    context["educational"].append(item["data"])
        
        # Build summary
        context["summary"] = self._build_context_summary(context)
        
        # Cache result
        self.cache[cache_key] = (datetime.now(), context)
        
        return context
    
    def _build_context_summary(self, context: Dict[str, Any]) -> str:
        """Build a concise summary from context."""
        parts = []
        
        # Crypto summary
        if context["crypto"]:
            crypto_lines = []
            for coin in context["crypto"][:3]:
                crypto_lines.append(
                    f"- {coin['symbol']}: {coin['coin']} (${coin['last_price']}, {coin['consensus']})"
                )
            parts.append("**Crypto Data:**\n" + "\n".join(crypto_lines))
        
        # FAQ summary
        if context["faq"]:
            faq = context["faq"][0]
            parts.append(f"**FAQ:** {faq['question']}")
        
        # Educational summary
        if context["educational"]:
            edu = context["educational"][0]
            parts.append(f"**Educational:** {edu['topic']}")
        
        return "\n\n".join(parts) if parts else "No relevant context found."
    
    # ========== Legacy compatibility methods ==========
    
    def get_coin_data(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Get crypto data by symbol (backwards compatible)."""
        symbol = symbol.upper()
        for record in self.crypto_data:
            if record.get("symbol") == symbol:
                return record
        return None
    
    def update_coin_data(self, symbol: str, new_data: Dict[str, Any]):
        """Update or add coin data."""
        symbol = symbol.upper()
        found = False
        for i, record in enumerate(self.crypto_data):
            if record.get("symbol") == symbol:
                self.crypto_data[i].update(new_data)
                found = True
                break
        
        if not found:
            new_data['symbol'] = symbol
            self.crypto_data.append(new_data)
        
        self._save_crypto_data()
        # Rebuild indices
        self._build_indices()
    
    def is_data_fresh(self, symbol: str, minutes: int = 5) -> bool:
        """Check if price data is fresh."""
        record = self.get_coin_data(symbol)
        if not record:
            return False
        
        timestamp = record.get("price_timestamp")
        if not timestamp:
            return False
        
        return not is_timestamp_stale(timestamp, minutes)
    
    def update_batch(self, updates: List[Dict[str, Any]]):
        """Batch update multiple coins efficiently."""
        for update in updates:
            symbol = update.get("symbol")
            if symbol:
                self.update_coin_data(symbol, update)
    
    def get_kb_stats(self) -> Dict[str, Any]:
        """Get knowledge base statistics."""
        return {
            "crypto_count": len(self.crypto_data),
            "faq_count": len(self.faq_data),
            "edu_count": len(self.edu_data),
            "total_items": len(self.crypto_data) + len(self.faq_data) + len(self.edu_data),
            "queries": self.stats["queries"],
            "cache_hits": self.stats["cache_hits"],
            "cache_hit_rate": self.stats["cache_hits"] / max(1, self.stats["queries"]),
            "semantic_searches": self.stats["semantic_searches"]
        }
    
    # Alias for backwards compatibility
    @property
    def data(self):
        """Alias to crypto_data for backwards compatibility."""
        return self.crypto_data
