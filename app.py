"""
Flask Web Server for Crypto Agent
Provides REST API and serves web interface
"""

from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_cors import CORS
from agent import CryptoAgent
import os

app = Flask(__name__, 
            template_folder='templates',
            static_folder='static')
CORS(app)

# Initialize agent
agent = CryptoAgent()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    """
    Chat endpoint for agent interaction.
    Returns JSON with response, chain of thought, and metadata.
    """
    try:
        data = request.json
        user_message = data.get('message', '')
        
        if not user_message:
            return jsonify({'error': 'No message provided'}), 400
        
        # Capture Chain of Thought by redirecting prints
        import io
        import sys
        from contextlib import redirect_stdout
        
        f = io.StringIO()
        with redirect_stdout(f):
            response = agent.process_query(user_message)
        
        captured = f.getvalue()
        
        # Parse captured output
        cot = ""
        tokens = 0
        for line in captured.split('\n'):
            if '[Chain of Thought]' in line:
                cot = line.replace('[Chain of Thought]', '').strip()
            elif '[Tokenization]' in line:
                import re
                match = re.search(r'(\d+) tokens', line)
                if match:
                    tokens = int(match.group(1))
        
        return jsonify({
            'response': response,
            'chain_of_thought': cot,
            'tokens': tokens,
            'status': 'success'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/reset', methods=['POST'])
def reset():
    """Reset conversation history."""
    global agent
    agent = CryptoAgent()
    return jsonify({'status': 'success', 'message': 'Conversation reset'})

@app.route('/api/kb', methods=['GET'])
def get_kb():
    """Get current KB data with optional filtering."""
    kb_type = request.args.get('type', 'crypto')  # crypto, faq, edu, all
    
    if kb_type == 'crypto':
        data = agent.kb.crypto_data
    elif kb_type == 'faq':
        data = agent.kb.faq_data
    elif kb_type == 'edu':
        data = agent.kb.edu_data
    else:  # all
        data = {
            'crypto': agent.kb.crypto_data,
            'faq': agent.kb.faq_data,
            'educational': agent.kb.edu_data
        }
    
    return jsonify({
        'data': data,
        'count': len(data) if isinstance(data, list) else sum(len(v) for v in data.values())
    })

@app.route('/api/kb/search', methods=['POST'])
def search_kb():
    """Semantic search endpoint."""
    try:
        data = request.json
        query = data.get('query', '')
        source = data.get('source', 'all')  # crypto, faq, edu, all
        top_k = data.get('top_k', 3)
        
        if not query:
            return jsonify({'error': 'No query provided'}), 400
        
        results = agent.kb.semantic_search(query, source, top_k)
        
        return jsonify({
            'results': [{'data': r[0], 'score': r[1]} for r in results],
            'count': len(results),
            'status': 'success'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/kb/stats', methods=['GET'])
def get_kb_stats():
    """Get KB statistics and analytics."""
    return jsonify(agent.kb.get_kb_stats())

@app.route('/api/kb/suggest', methods=['POST'])
def suggest_queries():
    """Get query suggestions based on KB content."""
    try:
        # Sample suggestions from different categories
        suggestions = {
            'price_queries': [
                'What is the price of Bitcoin?',
                'How much is Ethereum?',
                'Show me Solana price'
            ],
            'educational': [
                'What is Proof of Stake?',
                'Explain DeFi',
                'What is blockchain?'
            ],
            'faq': [
                'How do I store cryptocurrency safely?',
                'What is a private key?',
                'What are gas fees?'
            ],
            'metadata': [
                'Tell me about Cardano',
                'What consensus does Polkadot use?',
                'When was Solana launched?'
            ]
        }
        
        return jsonify(suggestions)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
