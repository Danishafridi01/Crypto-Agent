// Crypto Agent - Frontend JavaScript

const chatContainer = document.getElementById('chatContainer');
const userInput = document.getElementById('userInput');
const sendBtn = document.getElementById('sendBtn');
const resetBtn = document.getElementById('resetBtn');
const viewKbBtn = document.getElementById('viewKbBtn');
const kbModal = document.getElementById('kbModal');
const closeKbModal = document.getElementById('closeKbModal');
const tokenCounter = document.getElementById('tokenCounter');
const status = document.getElementById('status');

// Auto-resize textarea
userInput.addEventListener('input', function() {
    this.style.height = 'auto';
    this.style.height = this.scrollHeight + 'px';
});

// Send message on Enter (Shift+Enter for new line)
userInput.addEventListener('keydown', function(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
});

// Send button click
sendBtn.addEventListener('click', sendMessage);

// Quick action buttons
document.querySelectorAll('.quick-btn').forEach(btn => {
    btn.addEventListener('click', function() {
        const query = this.getAttribute('data-query');
        userInput.value = query;
        sendMessage();
    });
});

// Reset conversation
resetBtn.addEventListener('click', async () => {
    if (!confirm('Reset conversation? This will clear all history.')) return;
    
    try {
        const response = await fetch('/api/reset', { method: 'POST' });
        const data = await response.json();
        
        if (data.status === 'success') {
            chatContainer.innerHTML = '';
            addWelcomeMessage();
            updateStatus('Conversation reset', 'success');
        }
    } catch (error) {
        console.error('Reset error:', error);
        updateStatus('Reset failed', 'error');
    }
});

// View KB
viewKbBtn.addEventListener('click', async () => {
    kbModal.classList.add('active');
    const kbContent = document.getElementById('kbContent');
    kbContent.innerHTML = '<div class="loading"></div> Loading KB data...';
    
    try {
        const response = await fetch('/api/kb');
        const data = await response.json();
        
        kbContent.innerHTML = '';
        if (data.coins && data.coins.length > 0) {
            data.coins.forEach(coin => {
                const item = document.createElement('div');
                item.className = 'kb-item';
                item.innerHTML = `
                    <h3>${coin.coin} (${coin.symbol})</h3>
                    <p><strong>Launch Year:</strong> ${coin.launch_year}</p>
                    <p><strong>Consensus:</strong> ${coin.consensus}</p>
                    <p><strong>Last Price:</strong> $${coin.last_price}</p>
                    <p><strong>Updated:</strong> ${new Date(coin.price_timestamp).toLocaleString()}</p>
                `;
                kbContent.appendChild(item);
            });
        } else {
            kbContent.innerHTML = '<p>No data in Knowledge Base</p>';
        }
    } catch (error) {
        console.error('KB fetch error:', error);
        kbContent.innerHTML = '<p style="color: var(--danger);">Failed to load KB data</p>';
    }
});

closeKbModal.addEventListener('click', () => {
    kbModal.classList.remove('active');
});

kbModal.addEventListener('click', (e) => {
    if (e.target === kbModal) {
        kbModal.classList.remove('active');
    }
});

// Add welcome message
function addWelcomeMessage() {
    const welcome = document.createElement('div');
    welcome.className = 'welcome-message';
    welcome.innerHTML = `
        <div class="welcome-icon">🤖</div>
        <h2>Welcome to Crypto Agent</h2>
        <p>I'm an AI assistant powered by LLM technology with strict KB-First policy.</p>
        <div class="feature-grid">
            <div class="feature-card">
                <span class="feature-icon">🧠</span>
                <span>Chain of Thought</span>
            </div>
            <div class="feature-card">
                <span class="feature-icon">📚</span>
                <span>Knowledge Base</span>
            </div>
            <div class="feature-card">
                <span class="feature-icon">🔌</span>
                <span>API Integration</span>
            </div>
            <div class="feature-card">
                <span class="feature-icon">💬</span>
                <span>Context Aware</span>
            </div>
        </div>
        <div class="quick-actions">
            <p class="quick-label">Try these queries:</p>
            <button class="quick-btn" data-query="What is the price of Bitcoin?">💰 Bitcoin Price</button>
            <button class="quick-btn" data-query="Tell me about Ethereum">📖 About Ethereum</button>
            <button class="quick-btn" data-query="What is its consensus?">🔗 Follow-up Question</button>
        </div>
    `;
    chatContainer.appendChild(welcome);
    
    // Re-attach event listeners to quick buttons
    welcome.querySelectorAll('.quick-btn').forEach(btn => {
        btn.addEventListener('click', function() {
            const query = this.getAttribute('data-query');
            userInput.value = query;
            sendMessage();
        });
    });
}

// Send message function
async function sendMessage() {
    const message = userInput.value.trim();
    if (!message) return;
    
    // Remove welcome message if exists
    const welcome = chatContainer.querySelector('.welcome-message');
    if (welcome) welcome.remove();
    
    // Add user message
    addMessage('user', message);
    userInput.value = '';
    userInput.style.height = 'auto';
    
    // Disable input
    sendBtn.disabled = true;
    userInput.disabled = true;
    updateStatus('Thinking...', 'loading');
    
    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ message })
        });
        
        const data = await response.json();
        
        if (data.error) {
            addMessage('agent', `Error: ${data.error}`, null, 0);
            updateStatus('Error occurred', 'error');
        } else {
            addMessage('agent', data.response, data.chain_of_thought, data.tokens);
            updateStatus('Ready', 'success');
            tokenCounter.textContent = `Tokens: ${data.tokens}`;
        }
    } catch (error) {
        console.error('Chat error:', error);
        addMessage('agent', 'Connection error. Please try again.', null, 0);
        updateStatus('Connection error', 'error');
    } finally {
        sendBtn.disabled = false;
        userInput.disabled = false;
        userInput.focus();
    }
}

// Add message to chat
function addMessage(role, content, cot = null, tokens = 0) {
    const messageDiv = document.createElement('div');
    messageDiv.className = `message message-${role}`;
    
    let cotHtml = '';
    if (cot) {
        cotHtml = `
            <div class="cot-section">
                <div class="cot-label">🧠 Chain of Thought:</div>
                <div>${cot}</div>
            </div>
        `;
    }
    
    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    bubble.innerHTML = `
        <div class="message-meta">
            <span>${role === 'user' ? '👤 You' : '🤖 Agent'}</span>
            <span>•</span>
            <span>${new Date().toLocaleTimeString()}</span>
        </div>
        ${cotHtml}
        <div class="message-text">${formatMessage(content)}</div>
    `;
    
    messageDiv.appendChild(bubble);
    chatContainer.appendChild(messageDiv);
    
    // Scroll to bottom
    chatContainer.scrollTop = chatContainer.scrollHeight;
}

// Format message (preserve line breaks, highlight code, etc.)
function formatMessage(text) {
    return text
        .replace(/\n/g, '<br>')
        .replace(/`([^`]+)`/g, '<code>$1</code>');
}

// Update status indicator
function updateStatus(message, type = 'success') {
    status.textContent = message;
    status.className = `status status-${type}`;
}

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    updateStatus('Ready', 'success');
});
