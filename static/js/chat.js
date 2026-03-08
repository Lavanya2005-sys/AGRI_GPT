/* AgriGPT - Chat Page JavaScript
   Chat messaging, API calls, demo mode, source attribution */

let recentQuestions = JSON.parse(localStorage.getItem('agrigpt-recent') || '[]');

// Clear recent questions if they are in old format (strings instead of objects)
if (recentQuestions.length > 0 && typeof recentQuestions[0] === 'string') {
    recentQuestions = [];
    localStorage.setItem('agrigpt-recent', '[]');
}

// Translated questions for quick topics based on language
const translatedQuestions = {
    'pest_control': {
        'en': 'How to control pests?',
        'hi': 'कीटों को कैसे नियंत्रित करें?',
        'te': 'పురుగులను ఎలా నియంత్రించాలి?',
        'ta': 'பூச்சிகளை எப்படி கட்டுப்படுத்துவது?'
    },
    'crop_advice': {
        'en': 'What are the best crop practices?',
        'hi': 'सबसे अच्छी फसल प्रथाएं क्या हैं?',
        'te': 'ఉత్తమ పంట సాధనలు ఏమిటి?',
        'ta': 'சிறந்த பயிர் நடைமுறைகள் என்ன?'
    },
    'fertilizers': {
        'en': 'What fertilizers should I use?',
        'hi': 'मुझे कौन से उर्वरक का उपयोग करना चाहिए?',
        'te': 'నేను ఏ ఎరువులను ఉపయోగించాలి?',
        'ta': 'எந்த உரங்களைப் பயன்படுத்த வேண்டும்?'
    },
    'weather': {
        'en': 'What is the weather forecast?',
        'hi': 'मौसम का पूर्वानुमान क्या है?',
        'te': 'వాతావరణ సూచన ఏమిటి?',
        'ta': 'வானிலை முன்னறிவிப்பு என்ன?'
    },
    'market_prices': {
        'en': 'What are the current market prices?',
        'hi': 'वर्तमान बाजार भाव क्या हैं?',
        'te': 'ప్రస్తుత మార్కెట్ ధరలు ఏమిటి?',
        'ta': 'தற்போதைய சந்தை விலைகள் என்ன?'
    },
    'soil_health': {
        'en': 'Tell me about soil health',
        'hi': 'मिट्टी के स्वास्थ्य के बारे में बताएं',
        'te': 'మట్టి ఆరోగ్యం గురించి చెప్పండి',
        'ta': 'மண் சுகாதாரம் பற்றி சொல்லுங்கள்'
    },
    'govt_schemes': {
        'en': 'Tell me about government schemes',
        'hi': 'सरकारी योजनाओं के बारे में बताएं',
        'te': 'ప్రభుత్వ పథకాల గురించి చెప్పండి',
        'ta': 'அரசு திட்டங்கள் பற்றி சொல்லுங்கள்'
    },
    'crop_insurance': {
        'en': 'Tell me about crop insurance',
        'hi': 'फसल बीमा के बारे में बताएं',
        'te': 'పంట బీమా గురించి చెప్పండి',
        'ta': 'பயிர் காப்பீடு பற்றி சொல்லுங்கள்'
    }
};

function getTranslatedQuestion(topic) {
    const lang = localStorage.getItem('agrigpt-language') || 'en';
    if (translatedQuestions[topic] && translatedQuestions[topic][lang]) {
        return translatedQuestions[topic][lang];
    }
    return translatedQuestions[topic]['en'];
}

// Wrapper functions for quick topic buttons
function askPestControl() { askQuestion(getTranslatedQuestion('pest_control')); }
function askCropAdvice() { askQuestion(getTranslatedQuestion('crop_advice')); }
function askFertilizers() { askQuestion(getTranslatedQuestion('fertilizers')); }
function askWeather() { askQuestion(getTranslatedQuestion('weather')); }
function askMarketPrices() { askQuestion(getTranslatedQuestion('market_prices')); }
function askSoilHealth() { askQuestion(getTranslatedQuestion('soil_health')); }
function askGovtSchemes() { askQuestion(getTranslatedQuestion('govt_schemes')); }
function askCropInsurance() { askQuestion(getTranslatedQuestion('crop_insurance')); }

// ========== INITIALIZATION ==========
document.addEventListener('DOMContentLoaded', function () {
    updateRecentQuestions();
    
    // Show welcome message
    showWelcomeMessage();
    
    // Check URL params for auto-query or demo
    const params = new URLSearchParams(window.location.search);
    const query = params.get('q');
    const demo = params.get('demo');
    const topic = params.get('topic');

    if (query) {
        setTimeout(() => askQuestion(query), 500);
    } else if (demo === 'true') {
        setTimeout(runDemoMode, 800);
    } else if (topic) {
        const topicMap = {
            'crop': 'What are the best crop practices?',
            'insurance': 'Tell me about crop insurance schemes'
        };
        if (topicMap[topic]) setTimeout(() => askQuestion(topicMap[topic]), 500);
    }
});

function showWelcomeMessage() {
    const chatMessages = document.getElementById('chatMessages');
    const welcomeTitle = getTranslation('welcome_title') || 'Welcome to AgriGPT!';
    const welcomeMessage = getTranslation('welcome_message') || "I'm your AI agriculture assistant. I can help with:";
    const marketPricesText = getTranslation('market_prices_help') || 'Market Prices';
    const weatherText = getTranslation('weather_help') || 'Weather';
    const cropAdviceText = getTranslation('crop_advice_help') || 'Crop Advice';
    const fertilizersText = getTranslation('fertilizers_help') || 'Fertilizers';
    const pestControlText = getTranslation('pest_control_help') || 'Pest Control';
    const govtSchemesText = getTranslation('govt_schemes_help') || 'Govt Schemes';
    const tryQuickTopicText = getTranslation('try_quick_topic') || 'Try clicking a quick topic or type your question below!';
    const agrigptText = getTranslation('agrigpt') || 'AgriGPT';
    const justNowText = getTranslation('just_now') || 'Just now';
    
    chatMessages.innerHTML = `
        <div class="chat-message ai">
            <div class="message-avatar ai">🌾</div>
            <div>
                <div class="message-content">
                    <strong>${welcomeTitle} 🌾</strong><br><br>
                    ${welcomeMessage}<br><br>
                    📊 <strong>${marketPricesText}</strong> — "Tomato price in Hyderabad"<br>
                    🌤️ <strong>${weatherText}</strong> — "Rainfall forecast for Bangalore"<br>
                    🌱 <strong>${cropAdviceText}</strong> — "Best practices for rice"<br>
                    🧪 <strong>${fertilizersText}</strong> — "Fertilizer for wheat"<br>
                    🐛 <strong>${pestControlText}</strong> — "How to control stem borer"<br>
                    🏛️ <strong>${govtSchemesText}</strong> — "PM Kisan details"<br><br>
                    <em>${tryQuickTopicText}</em>
                </div>
                <div class="message-time">${agrigptText} • ${justNowText}</div>
            </div>
        </div>
    `;
}

// ========== SEND MESSAGE ==========
function sendMessage() {
    const input = document.getElementById('chatInput');
    const query = input.value.trim();
    if (!query) return;

    input.value = '';
    askQuestion(query);
}

// Location is now managed globally in main.js (AgriGPTLocation)

// Check if query is weather-related
function isWeatherQuery(query) {
    const weatherKeywords = [
        'weather', 'rain', 'rainfall', 'temperature', 'humidity', 
        'forecast', 'monsoon', 'climate', 'mausam', 'mosam',
        'వాతావరణం', 'వర్షం', 'మోసం', 'మాసం'
    ];
    const queryLower = query.toLowerCase();
    return weatherKeywords.some(keyword => queryLower.includes(keyword));
}

// Extract city name from weather query as fallback
function extractCityFromQuery(query) {
    const patterns = [
        /weather\s+(?:in|at|for)\s+([a-zA-Z\s]+)/i,
        /rain\s+(?:in|at|for)\s+([a-zA-Z\s]+)/i,
        /forecast\s+(?:in|at|for)\s+([a-zA-Z\s]+)/i,
        /mausam\s+([a-zA-Z\s]+)/i,
        /mosam\s+([a-zA-Z\s]+)/i
    ];
    
    for (const pattern of patterns) {
        const match = query.match(pattern);
        if (match) {
            return match[1].trim();
        }
    }
    return null;
}



// Update location status indicator
function updateLocationStatus(hasLocation) {
    const statusEl = document.getElementById('locationStatus');
    if (!statusEl) return;
    
    if (hasLocation && AgriGPTLocation.hasLocation()) {
        statusEl.innerHTML = '📍 <span style="color:green;">Location active: ' + AgriGPTLocation.getDisplayName() + '</span>';
    } else if (AgriGPTLocation.permissionGranted === false) {
        statusEl.innerHTML = '📍 <span style="color:orange;">Location denied</span>';
    } else {
        statusEl.innerHTML = '';
    }
}

// Store pending weather query
let pendingWeatherQuery = null;

// Show location request button in chat
function showLocationRequest(originalQuery = null) {
    // Store the query to retry after getting location
    pendingWeatherQuery = originalQuery;
    
    const chatMessages = document.getElementById('chatMessages');
    const div = document.createElement('div');
    div.className = 'chat-message ai location-request';
    div.id = 'locationRequestMsg';
    
    const locationBtnText = getTranslation('share_location') || '📍 Share My Location for Weather';
    const orTypeText = getTranslation('or_type_city') || 'Or type: "Weather in [your city]"';
    
    div.innerHTML = `
        <div class="message-avatar ai">🌾</div>
        <div>
            <div class="message-content">
                <p>To show weather for your area, please share your location:</p>
                <button onclick="handleLocationRequest()" style="margin-top:10px;padding:10px 20px;background:#4CAF50;color:white;border:none;border-radius:5px;cursor:pointer;font-size:1rem;">
                    ${locationBtnText}
                </button>
                <p style="margin-top:10px;font-size:0.9rem;color:var(--text-muted);">${orTypeText}</p>
            </div>
        </div>
    `;
    
    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// Handle location request button click
async function handleLocationRequest() {
    try {
        await requestGPSLocation(); // Use shared function from main.js
        
        // Remove the location request message
        const msg = document.getElementById('locationRequestMsg');
        if (msg) msg.remove();
        
        // If there was a pending weather query, retry it now with location
        if (pendingWeatherQuery) {
            console.log('[AgriGPT] Retrying weather query with new location:', pendingWeatherQuery);
            const query = pendingWeatherQuery;
            pendingWeatherQuery = null; // Clear it
            
            // Show typing and retry the query
            const typingId = showTyping();
            
            const requestBody = {
                query: query,
                lang: currentLang || 'en',
                lat: AgriGPTLocation.lat,
                lon: AgriGPTLocation.lon
            };
            
            try {
                const response = await fetch('/api/chat', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(requestBody)
                });

                const data = await response.json();
                removeTyping(typingId);
                appendAIMessage(data);
            } catch (error) {
                removeTyping(typingId);
                appendMessage('ai', '❌ Sorry, there was an error processing your request. Please try again.');
            }
        } else {
            // Show success message with location
            appendMessage('ai', `✅ Location set to: ${AgriGPTLocation.getDisplayName()}. You can now ask about weather!`);
        }
    } catch (error) {
        appendMessage('ai', '❌ Could not get location. Please type your city name instead. Example: "Weather in Vellore"');
    }
}

async function askQuestion(query) {
    const chatMessages = document.getElementById('chatMessages');

    // Add user message
    appendMessage('user', query);
    addToRecent(query);

    // Show typing indicator
    const typingId = showTyping();

    // Prepare request body
    const requestBody = {
        query: query,
        lang: currentLang || 'en'
    };

    // If weather query, handle location
    if (isWeatherQuery(query)) {
        // Check if user specified a city in the query
        const cityFromQuery = extractCityFromQuery(query);
        
        if (cityFromQuery) {
            // User specified a city, use that
            requestBody.location = cityFromQuery;
            console.log('[AgriGPT] Using city from query:', cityFromQuery);
        } else if (AgriGPTLocation.hasLocation()) {
            // Use shared GPS location from main.js
            requestBody.lat = AgriGPTLocation.lat;
            requestBody.lon = AgriGPTLocation.lon;
            console.log('[AgriGPT] Using shared GPS location:', requestBody.lat, requestBody.lon);
        } else {
            // No location yet - show button to get location
            console.log('[AgriGPT] Weather query without location - showing request button');
            removeTyping(typingId);
            showLocationRequest(query);
            return;
        }
    }

    try {
        const response = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(requestBody)
        });

        const data = await response.json();
        removeTyping(typingId);

        // Add AI response
        appendAIMessage(data);

    } catch (error) {
        removeTyping(typingId);
        appendMessage('ai', '❌ Sorry, there was an error processing your request. Please try again.');
    }
}

// ========== MESSAGE RENDERING ==========
function appendMessage(type, text) {
    const chatMessages = document.getElementById('chatMessages');
    const div = document.createElement('div');
    div.className = `chat-message ${type}`;

    const avatar = document.createElement('div');
    avatar.className = `message-avatar ${type}`;
    avatar.textContent = type === 'user' ? '👤' : '🌾';

    const wrapper = document.createElement('div');
    const content = document.createElement('div');
    content.className = 'message-content';
    content.innerHTML = formatMarkdown(text);

    const time = document.createElement('div');
    time.className = 'message-time';
    const youText = getTranslation('you') || 'You';
    const agrigptText = getTranslation('agrigpt') || 'AgriGPT';
    time.textContent = (type === 'user' ? youText : agrigptText) + ' • ' + getTimeString();

    wrapper.appendChild(content);
    wrapper.appendChild(time);
    div.appendChild(avatar);
    div.appendChild(wrapper);

    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function appendAIMessage(data) {
    const chatMessages = document.getElementById('chatMessages');
    const div = document.createElement('div');
    div.className = 'chat-message ai';

    const avatar = document.createElement('div');
    avatar.className = 'message-avatar ai';
    avatar.textContent = '🌾';

    const wrapper = document.createElement('div');
    wrapper.style.maxWidth = '100%';

    const content = document.createElement('div');
    content.className = 'message-content';

    // Main answer
    let html = formatMarkdown(data.answer || 'No response generated.');

    // AI enhanced response
    if (data.ai_enhanced) {
        html += '<br><br><strong>🤖 AI Enhanced Answer:</strong><br>' + formatMarkdown(data.ai_enhanced);
    }

    content.innerHTML = html;

    // Source badges
    if (data.sources && data.sources.length > 0) {
        const sourcesDiv = document.createElement('div');
        sourcesDiv.style.marginTop = '10px';
        data.sources.forEach(src => {
            const badge = document.createElement('span');
            badge.className = 'source-badge';
            badge.textContent = '📚 ' + src;
            sourcesDiv.appendChild(badge);
        });
        content.appendChild(sourcesDiv);
    }

    // Message actions
    const actions = document.createElement('div');
    actions.className = 'message-actions';
    const copyText = getTranslation('copy') || 'Copy';
    const regenerateText = getTranslation('regenerate') || 'Regenerate';
    actions.innerHTML = `
        <button onclick="copyAnswer(this)">📋 ${copyText}</button>
        <button onclick="regenerateAnswer('${encodeURIComponent(data.entities?.crop || '')}')">🔄 ${regenerateText}</button>
    `;

    // Explainability panel
    if (data.explainability) {
        const explain = document.createElement('details');
        explain.className = 'explainability';
        const exp = data.explainability;
        const howGeneratedText = getTranslation('how_generated') || 'How this answer was generated';
        const intentDetectedText = getTranslation('intent_detected') || 'Intent Detected';
        const confidenceText = getTranslation('confidence') || 'Confidence';
        const keywordsMatchedText = getTranslation('keywords_matched') || 'Keywords Matched';
        const entitiesFoundText = getTranslation('entities_found') || 'Entities Found';
        const dataSourceText = getTranslation('data_source') || 'Data Source';
        const aiModeText = getTranslation('ai_mode') || 'AI Mode';
        explain.innerHTML = `
            <summary>🔍 ${howGeneratedText}</summary>
            <div class="detail-row"><span>${intentDetectedText}</span><span>${exp.intent_detected || 'N/A'}</span></div>
            <div class="detail-row"><span>${confidenceText}</span><span>${Math.round((exp.confidence || 0) * 100)}%</span></div>
            <div class="detail-row"><span>${keywordsMatchedText}</span><span>${(exp.matched_keywords || []).join(', ') || 'none'}</span></div>
            <div class="detail-row"><span>${entitiesFoundText}</span><span>${Object.entries(exp.entities_found || {}).map(([k, v]) => k + ': ' + v).join(', ') || 'none'}</span></div>
            <div class="detail-row"><span>${dataSourceText}</span><span>${exp.data_source || 'N/A'}</span></div>
            <div class="detail-row"><span>${aiModeText}</span><span>${exp.ai_mode || 'local'}</span></div>
        `;
        content.appendChild(explain);
    }

    // Market price table
    if (data.type === 'market_price' && data.data && data.data.length > 1) {
        const table = document.createElement('table');
        table.className = 'data-table';
        table.style.marginTop = '12px';
        table.style.fontSize = '0.85rem';
        const cropText = getTranslation('crop') || 'Crop';
        const marketText = getTranslation('market') || 'Market';
        const minPriceText = getTranslation('min_price') || 'Min ₹';
        const maxPriceText = getTranslation('max_price') || 'Max ₹';
        const modalPriceText = getTranslation('modal_price') || 'Modal ₹';
        table.innerHTML = `
            <thead><tr><th>${cropText}</th><th>${marketText}</th><th>${minPriceText}</th><th>${maxPriceText}</th><th>${modalPriceText}</th></tr></thead>
            <tbody>${data.data.slice(0, 10).map(d => `
                <tr><td>${d.crop}</td><td>${d.market}</td><td>${d.min_price}</td><td>${d.max_price}</td><td>${d.modal_price}</td></tr>
            `).join('')}</tbody>
        `;
        content.appendChild(table);
    }

    const time = document.createElement('div');
    time.className = 'message-time';
    time.textContent = 'AgriGPT • ' + getTimeString();

    wrapper.appendChild(content);
    wrapper.appendChild(actions);
    wrapper.appendChild(time);
    div.appendChild(avatar);
    div.appendChild(wrapper);

    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// ========== TYPING INDICATOR ==========
function showTyping() {
    const chatMessages = document.getElementById('chatMessages');
    const div = document.createElement('div');
    div.className = 'chat-message ai';
    div.id = 'typing-' + Date.now();

    div.innerHTML = `
        <div class="message-avatar ai">🌾</div>
        <div>
            <div class="message-content">
                <div class="typing-indicator">
                    <span></span><span></span><span></span>
                </div>
            </div>
        </div>
    `;

    chatMessages.appendChild(div);
    chatMessages.scrollTop = chatMessages.scrollHeight;
    return div.id;
}

function removeTyping(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
}

// ========== ACTIONS ==========
function copyAnswer(btn) {
    const content = btn.closest('.chat-message').querySelector('.message-content');
    navigator.clipboard.writeText(content.innerText).then(() => {
        const copiedText = getTranslation('answer_copied') || 'Answer copied!';
        showToast('📋 ' + copiedText);
    });
}

function regenerateAnswer(query) {
    if (query) askQuestion(decodeURIComponent(query));
}

function clearChat() {
    const chatMessages = document.getElementById('chatMessages');
    const chatClearedText = getTranslation('chat_cleared') || 'Chat cleared! Ask me anything about agriculture.';
    const agrigptText = getTranslation('agrigpt') || 'AgriGPT';
    chatMessages.innerHTML = `
        <div class="chat-message ai">
            <div class="message-avatar ai">🌾</div>
            <div>
                <div class="message-content">${chatClearedText} 🌾</div>
                <div class="message-time">${agrigptText} • ${getTimeString()}</div>
            </div>
        </div>
    `;
}

// ========== RECENT QUESTIONS ==========
function addToRecent(query) {
    const currentLang = localStorage.getItem('agrigpt-language') || 'en';
    
    // Store as object with language info
    const questionObj = { text: query, lang: currentLang };
    
    // Filter out duplicates (checking both old string format and new object format)
    recentQuestions = recentQuestions.filter(q => {
        const qText = typeof q === 'object' ? q.text : q;
        return qText !== query;
    });
    
    recentQuestions.unshift(questionObj);
    if (recentQuestions.length > 5) recentQuestions = recentQuestions.slice(0, 5);
    localStorage.setItem('agrigpt-recent', JSON.stringify(recentQuestions));
    updateRecentQuestions();
}

function updateRecentQuestions() {
    const container = document.getElementById('recentQuestions');
    if (!container) return;

    if (recentQuestions.length === 0) {
        const noRecentText = getTranslation('no_recent') || 'No recent questions yet';
        container.innerHTML = `<p style="color:var(--text-muted);font-size:0.85rem;padding:8px;" data-i18n="no_recent">${noRecentText}</p>`;
        return;
    }

    // Get current language
    const currentLang = localStorage.getItem('agrigpt-language') || 'en';
    
    container.innerHTML = recentQuestions.map(q => {
        // Check if this is an old format (string) or new format (object)
        let questionText = q;
        let questionLang = 'en';
        
        if (typeof q === 'object' && q.text) {
            questionText = q.text;
            questionLang = q.lang || 'en';
        }
        
        // If question language doesn't match current language, show translation hint
        let displayText = questionText;
        if (questionLang !== currentLang && currentLang !== 'en') {
            // Try to find translation for this question
            for (const [topic, translations] of Object.entries(translatedQuestions)) {
                if (translations[questionLang] === questionText && translations[currentLang]) {
                    displayText = translations[currentLang];
                    break;
                }
            }
        }
        
        return `<button class="sidebar-btn" onclick="askQuestion('${displayText.replace(/'/g, "\\'")}')" title="${displayText}">💬 ${displayText.length > 30 ? displayText.slice(0, 30) + '...' : displayText}</button>`;
    }).join('');
}

// ========== DEMO MODE ==========
async function runDemoMode() {
    const demoQueries = [
        'What is the wheat price today?',
        'Best fertilizer for rice',
        'Rainfall forecast for Hyderabad',
        'How to control fall army worm in maize?',
        'PM Kisan scheme details'
    ];

    const demoStartedText = getTranslation('demo_started') || 'Demo Mode: Running 5 sample queries...';
    showToast('▶️ ' + demoStartedText);

    for (let i = 0; i < demoQueries.length; i++) {
        await new Promise(resolve => setTimeout(resolve, 2000));
        await askQuestion(demoQueries[i]);
    }

    const demoCompleteText = getTranslation('demo_complete') || 'Demo complete! Try your own questions.';
    showToast('✅ ' + demoCompleteText);
}

// Listen for language changes and refresh welcome message
document.addEventListener('languageChanged', function() {
    // Only refresh welcome if chat is empty (only has welcome message)
    const chatMessages = document.getElementById('chatMessages');
    const messages = chatMessages.querySelectorAll('.chat-message');
    if (messages.length === 1 && messages[0].querySelector('.message-content').textContent.includes('Welcome') || 
        messages.length === 1 && messages[0].querySelector('.message-content').textContent.includes('स्वागत') ||
        messages.length === 1 && messages[0].querySelector('.message-content').textContent.includes('స్వాగతం')) {
        showWelcomeMessage();
    }
});
