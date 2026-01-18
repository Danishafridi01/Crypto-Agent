"""
Knowledge Base Manager
Administrative utilities for KB management, validation, and analytics
"""

import json
import os
import argparse
from typing import Dict, Any, List
from datetime import datetime
from kb_enhanced import KnowledgeBaseEnhanced


class KBManager:
    """Knowledge Base management utilities."""
    
    def __init__(self):
        self.kb = KnowledgeBaseEnhanced()
    
    def validate_kb(self) -> Dict[str, Any]:
        """
        Validate knowledge base data integrity.
        Returns validation report.
        """
        report = {
            "status": "valid",
            "errors": [],
            "warnings": [],
            "stats": {}
        }
        
        # Validate crypto data
        crypto_errors = self._validate_crypto_data()
        report["errors"].extend(crypto_errors)
        
        # Validate FAQ data
        faq_errors = self._validate_faq_data()
        report["errors"].extend(faq_errors)
        
        # Validate educational data
        edu_errors = self._validate_edu_data()
        report["errors"].extend(edu_errors)
        
        # Check for stale data
        stale_count = 0
        for coin in self.kb.crypto_data:
            if not self.kb.is_data_fresh(coin['symbol'], minutes=60):
                stale_count += 1
        
        if stale_count > 0:
            report["warnings"].append(f"{stale_count} cryptocurrencies have stale price data (>60 min old)")
        
        # Set overall status
        if report["errors"]:
            report["status"] = "invalid"
        elif report["warnings"]:
            report["status"] = "valid_with_warnings"
        
        # Add stats
        report["stats"] = self.kb.get_kb_stats()
        
        return report
    
    def _validate_crypto_data(self) -> List[str]:
        """Validate cryptocurrency data schema."""
        errors = []
        required_fields = ['coin', 'symbol', 'launch_year', 'consensus', 'last_price']
        
        for i, coin in enumerate(self.kb.crypto_data):
            for field in required_fields:
                if field not in coin:
                    errors.append(f"Crypto entry {i} ({coin.get('symbol', 'UNKNOWN')}) missing required field: {field}")
            
            # Validate data types
            if 'last_price' in coin and not isinstance(coin['last_price'], (int, float)):
                errors.append(f"Crypto {coin['symbol']} has invalid price type")
            
            if 'launch_year' in coin and not isinstance(coin['launch_year'], int):
                errors.append(f"Crypto {coin['symbol']} has invalid launch_year type")
        
        return errors
    
    def _validate_faq_data(self) -> List[str]:
        """Validate FAQ data schema."""
        errors = []
        required_fields = ['id', 'category', 'question', 'answer']
        
        for i, faq in enumerate(self.kb.faq_data):
            for field in required_fields:
                if field not in faq:
                    errors.append(f"FAQ entry {i} ({faq.get('id', 'UNKNOWN')}) missing required field: {field}")
        
        return errors
    
    def _validate_edu_data(self) -> List[str]:
        """Validate educational data schema."""
        errors = []
        required_fields = ['id', 'category', 'topic', 'content']
        
        for i, edu in enumerate(self.kb.edu_data):
            for field in required_fields:
                if field not in edu:
                    errors.append(f"Educational entry {i} ({edu.get('id', 'UNKNOWN')}) missing required field: {field}")
        
        return errors
    
    def generate_kb_report(self) -> str:
        """Generate comprehensive KB analytics report."""
        stats = self.kb.get_kb_stats()
        
        report = f"""
╔══════════════════════════════════════════════════════════════╗
║          KNOWLEDGE BASE ANALYTICS REPORT                     ║
╚══════════════════════════════════════════════════════════════╝

📊 DATA STATISTICS
  • Total Items: {stats['total_items']}
  • Cryptocurrencies: {stats['crypto_count']}
  • FAQ Entries: {stats['faq_count']}
  • Educational Topics: {stats['edu_count']}

🔍 USAGE STATISTICS
  • Total Queries: {stats['queries']}
  • Cache Hits: {stats['cache_hits']}
  • Cache Hit Rate: {stats['cache_hit_rate']:.2%}
  • Semantic Searches: {stats['semantic_searches']}

💰 CRYPTOCURRENCY COVERAGE
"""
        
        # Top cryptocurrencies by market cap
        sorted_coins = sorted(self.kb.crypto_data, 
                            key=lambda x: x.get('market_cap', 0), 
                            reverse=True)[:10]
        
        for coin in sorted_coins:
            market_cap = coin.get('market_cap', 0)
            market_cap_str = f"${market_cap/1e9:.1f}B" if market_cap else "N/A"
            report += f"  • {coin['symbol']}: {coin['coin']} - Market Cap: {market_cap_str}\n"
        
        # FAQ categories
        faq_categories = {}
        for faq in self.kb.faq_data:
            cat = faq.get('category', 'unknown')
            faq_categories[cat] = faq_categories.get(cat, 0) + 1
        
        report += "\n❓ FAQ CATEGORIES\n"
        for cat, count in sorted(faq_categories.items()):
            report += f"  • {cat.capitalize()}: {count} questions\n"
        
        # Educational topics
        edu_categories = {}
        for edu in self.kb.edu_data:
            cat = edu.get('category', 'unknown')
            edu_categories[cat] = edu_categories.get(cat, 0) + 1
        
        report += "\n📚 EDUCATIONAL TOPICS\n"
        for cat, count in sorted(edu_categories.items()):
            report += f"  • {cat.replace('_', ' ').title()}: {count} topics\n"
        
        # Data freshness
        fresh_count = sum(1 for coin in self.kb.crypto_data 
                         if self.kb.is_data_fresh(coin['symbol'], minutes=60))
        stale_count = len(self.kb.crypto_data) - fresh_count
        
        report += f"\n🕐 DATA FRESHNESS\n"
        report += f"  • Fresh (<60 min): {fresh_count} coins\n"
        report += f"  • Stale (>60 min): {stale_count} coins\n"
        
        report += f"\n📅 Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        report += "═" * 62 + "\n"
        
        return report
    
    def import_bulk_data(self, filepath: str, data_type: str) -> Dict[str, Any]:
        """
        Import bulk data from JSON file.
        
        Args:
            filepath: Path to JSON file
            data_type: Type of data ("crypto", "faq", "edu")
        
        Returns:
            Import result summary
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if not isinstance(data, list):
                return {"success": False, "error": "Data must be a JSON array"}
            
            imported = 0
            if data_type == "crypto":
                for item in data:
                    if 'symbol' in item:
                        self.kb.update_coin_data(item['symbol'], item)
                        imported += 1
            elif data_type == "faq":
                self.kb.faq_data.extend(data)
                imported = len(data)
            elif data_type == "edu":
                self.kb.edu_data.extend(data)
                imported = len(data)
            else:
                return {"success": False, "error": f"Unknown data type: {data_type}"}
            
            # Rebuild indices
            self.kb._build_indices()
            
            return {
                "success": True,
                "imported": imported,
                "message": f"Successfully imported {imported} {data_type} items"
            }
        
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def export_kb(self, output_dir: str = "kb_export") -> Dict[str, Any]:
        """Export all KB data to backup directory."""
        try:
            os.makedirs(output_dir, exist_ok=True)
            
            # Export crypto data
            with open(os.path.join(output_dir, "crypto_backup.json"), 'w', encoding='utf-8') as f:
                json.dump(self.kb.crypto_data, f, indent=2)
            
            # Export FAQ data
            with open(os.path.join(output_dir, "faq_backup.json"), 'w', encoding='utf-8') as f:
                json.dump(self.kb.faq_data, f, indent=2)
            
            # Export educational data
            with open(os.path.join(output_dir, "edu_backup.json"), 'w', encoding='utf-8') as f:
                json.dump(self.kb.edu_data, f, indent=2)
            
            return {
                "success": True,
                "message": f"KB exported to {output_dir}",
                "files": ["crypto_backup.json", "faq_backup.json", "edu_backup.json"]
            }
        
        except Exception as e:
            return {"success": False, "error": str(e)}


def main():
    """CLI interface for KB manager."""
    parser = argparse.ArgumentParser(description="Knowledge Base Manager")
    parser.add_argument('--validate', action='store_true', help="Validate KB data")
    parser.add_argument('--stats', action='store_true', help="Show KB statistics")
    parser.add_argument('--export', type=str, metavar='DIR', help="Export KB to directory")
    parser.add_argument('--import', dest='import_file', type=str, metavar='FILE', help="Import data from file")
    parser.add_argument('--type', type=str, choices=['crypto', 'faq', 'edu'], help="Data type for import")
    
    args = parser.parse_args()
    
    manager = KBManager()
    
    if args.validate:
        print("\n🔍 Validating Knowledge Base...\n")
        report = manager.validate_kb()
        print(f"Status: {report['status'].upper()}")
        
        if report['errors']:
            print(f"\n❌ ERRORS ({len(report['errors'])}):")
            for error in report['errors']:
                print(f"  • {error}")
        
        if report['warnings']:
            print(f"\n⚠️  WARNINGS ({len(report['warnings'])}):")
            for warning in report['warnings']:
                print(f"  • {warning}")
        
        if report['status'] == 'valid':
            print("\n✅ Knowledge Base is valid!")
    
    elif args.stats:
        print(manager.generate_kb_report())
    
    elif args.export:
        result = manager.export_kb(args.export)
        if result['success']:
            print(f"✅ {result['message']}")
        else:
            print(f"❌ Export failed: {result['error']}")
    
    elif args.import_file:
        if not args.type:
            print("❌ Error: --type required for import (crypto, faq, or edu)")
            return
        
        result = manager.import_bulk_data(args.import_file, args.type)
        if result['success']:
            print(f"✅ {result['message']}")
        else:
            print(f"❌ Import failed: {result['error']}")
    
    else:
        parser.print_help()


if __name__ == '__main__':
    main()
