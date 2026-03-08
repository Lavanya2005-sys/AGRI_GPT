/* AgriGPT - Main JavaScript
   Navigation, Dark Mode, Language, Voice Input, Farmer Mode, GPS Location */

// ========== GLOBAL GPS LOCATION ==========
// Shared across all pages for weather, market, crops, chat
const AgriGPTLocation = {
    lat: null,
    lon: null,
    city: null,
    state: null,
    permissionGranted: false,
    
    // Save to localStorage
    save() {
        localStorage.setItem('agrigpt-location', JSON.stringify({
            lat: this.lat,
            lon: this.lon,
            city: this.city,
            state: this.state,
            permissionGranted: this.permissionGranted
        }));
    },
    
    // Load from localStorage
    load() {
        const saved = localStorage.getItem('agrigpt-location');
        if (saved) {
            const data = JSON.parse(saved);
            this.lat = data.lat;
            this.lon = data.lon;
            this.city = data.city;
            this.state = data.state;
            this.permissionGranted = data.permissionGranted;
            return true;
        }
        return false;
    },
    
    // Clear location
    clear() {
        this.lat = null;
        this.lon = null;
        this.city = null;
        this.state = null;
        this.permissionGranted = false;
        localStorage.removeItem('agrigpt-location');
    },
    
    // Check if we have location
    hasLocation() {
        return this.lat !== null && this.lon !== null;
    },
    
    // Get location display name
    getDisplayName() {
        if (this.city && this.state) {
            return `${this.city}, ${this.state}`;
        } else if (this.city) {
            return this.city;
        } else if (this.hasLocation()) {
            return `${this.lat.toFixed(2)}, ${this.lon.toFixed(2)}`;
        }
        return 'Unknown Location';
    }
};

// Load saved location on startup
AgriGPTLocation.load();

// Request GPS location with user permission
function requestGPSLocation() {
    return new Promise((resolve, reject) => {
        if (!navigator.geolocation) {
            reject(new Error('Geolocation not supported'));
            return;
        }
        
        navigator.geolocation.getCurrentPosition(
            (position) => {
                AgriGPTLocation.lat = position.coords.latitude;
                AgriGPTLocation.lon = position.coords.longitude;
                AgriGPTLocation.permissionGranted = true;
                AgriGPTLocation.save();
                console.log('[AgriGPT] GPS Location obtained:', AgriGPTLocation.lat, AgriGPTLocation.lon);
                resolve(AgriGPTLocation);
            },
            (error) => {
                console.error('[AgriGPT] GPS Error:', error);
                reject(error);
            },
            {
                enableHighAccuracy: true,
                timeout: 10000,
                maximumAge: 600000
            }
        );
    });
}

// ========== DARK MODE ==========
function toggleDarkMode() {
    const html = document.documentElement;
    const current = html.getAttribute('data-theme');
    const next = current === 'dark' ? 'light' : 'dark';
    html.setAttribute('data-theme', next);
    localStorage.setItem('agrigpt-theme', next);
    const btn = document.getElementById('darkModeToggle');
    if (btn) btn.textContent = next === 'dark' ? '☀️' : '🌙';
}

// Load saved theme
(function() {
    const saved = localStorage.getItem('agrigpt-theme');
    if (saved) {
        document.documentElement.setAttribute('data-theme', saved);
    }
})();

// ========== NAVIGATION ==========
function toggleNav() {
    const nav = document.getElementById('mainNav');
    if (nav) nav.classList.toggle('open');
}

function toggleSidebar() {
    const sidebar = document.getElementById('chatSidebar');
    if (sidebar) sidebar.classList.toggle('open');
}

// Close mobile nav on link click
document.addEventListener('click', function(e) {
    if (e.target.matches('.nav a')) {
        const nav = document.getElementById('mainNav');
        if (nav) nav.classList.remove('open');
    }
});

// ========== LANGUAGE ==========
let currentLang = localStorage.getItem('agrigpt-lang') || 'en';
let currentTranslations = {};

function getTranslation(key) {
    return currentTranslations[key] || null;
}

function changeLanguage(lang) {
    currentLang = lang;
    localStorage.setItem('agrigpt-lang', lang);
    // Fetch translations
    fetch('/api/translations?lang=' + lang)
        .then(r => r.json())
        .then(data => {
            currentTranslations = data;
            applyTranslations(data);
            // Dispatch event for other scripts to refresh
            document.dispatchEvent(new CustomEvent('languageChanged', { detail: { lang: lang } }));
        })
        .catch(() => {});
}

function applyTranslations(strings) {
    // Update elements with data-i18n attribute
    document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.getAttribute('data-i18n');
        if (strings[key]) {
            // Preserve emoji prefixes (like 🌾, 📊, etc.)
            const text = strings[key];
            const originalText = el.textContent;
            // Check if element starts with an emoji
            const emojiMatch = originalText.match(/^(\s*[\u{1F300}-\u{1F9FF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}\u{1F900}-\u{1F9FF}\u{1F1E0}-\u{1F1FF}\u{1F680}-\u{1F6FF}\u{1F600}-\u{1F64F}])/u);
            if (emojiMatch && !text.includes(emojiMatch[0].trim())) {
                el.textContent = emojiMatch[0].trim() + ' ' + text;
            } else {
                el.textContent = text;
            }
        }
    });
    // Update placeholders
    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
        const key = el.getAttribute('data-i18n-placeholder');
        if (strings[key]) el.placeholder = strings[key];
    });
    // Update title attributes
    document.querySelectorAll('[data-i18n-title]').forEach(el => {
        const key = el.getAttribute('data-i18n-title');
        if (strings[key]) el.title = strings[key];
    });
}

// Set saved language selector
(function() {
    const selector = document.getElementById('langSelector');
    if (selector) selector.value = currentLang;
})();

// ========== VOICE INPUT ==========
function startVoiceInput(inputId) {
    if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
        showToast('Voice input not supported in this browser. Try Chrome.');
        return;
    }

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    const recognition = new SpeechRecognition();

    // Set language based on current selection
    const langMap = { 'en': 'en-IN', 'hi': 'hi-IN', 'te': 'te-IN' };
    recognition.lang = langMap[currentLang] || 'en-IN';
    recognition.continuous = false;
    recognition.interimResults = false;

    const voiceBtn = document.getElementById('voiceBtn') || document.getElementById('heroVoice');
    if (voiceBtn) voiceBtn.classList.add('recording');

    recognition.onresult = function(event) {
        const text = event.results[0][0].transcript;
        const input = document.getElementById(inputId);
        if (input) {
            input.value = text;
            input.focus();
        }
        if (voiceBtn) voiceBtn.classList.remove('recording');
        const heardText = getTranslation('heard') || 'Heard';
        showToast('🎤 ' + heardText + ': "' + text + '"');
    };

    recognition.onerror = function(event) {
        if (voiceBtn) voiceBtn.classList.remove('recording');
        const voiceErrorText = getTranslation('voice_error') || 'Voice error';
        showToast(voiceErrorText + ': ' + event.error);
    };

    recognition.onend = function() {
        if (voiceBtn) voiceBtn.classList.remove('recording');
    };

    recognition.start();
    const listeningText = getTranslation('listening') || 'Listening... Speak now';
    showToast('🎤 ' + listeningText);
}

// ========== FARMER MODE ==========
function toggleFarmerMode() {
    document.body.classList.toggle('farmer-mode');
    const active = document.body.classList.contains('farmer-mode');
    localStorage.setItem('agrigpt-farmer-mode', active);
    const btn = document.getElementById('farmerModeBtn');
    if (btn) btn.style.background = active ? 'var(--primary)' : '';
    if (btn) btn.style.color = active ? 'white' : '';
    showToast(active ? '👨‍🌾 Farmer Mode ON - Larger text & buttons' : '👨‍🌾 Farmer Mode OFF');
}

// Load farmer mode
(function() {
    if (localStorage.getItem('agrigpt-farmer-mode') === 'true') {
        document.body.classList.add('farmer-mode');
    }
})();

// ========== TOAST NOTIFICATIONS ==========
function showToast(message, duration = 3000) {
    const existing = document.querySelector('.toast');
    if (existing) existing.remove();

    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.textContent = message;
    document.body.appendChild(toast);

    setTimeout(() => { toast.remove(); }, duration);
}

// ========== UTILITY ==========
function formatMarkdown(text) {
    // Simple markdown to HTML conversion
    return text
        .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
        .replace(/\*(.*?)\*/g, '<em>$1</em>')
        .replace(/_(.*?)_/g, '<em>$1</em>')
        .replace(/\n/g, '<br>');
}

function getTimeString() {
    return new Date().toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' });
}
// Load translations when page loads
document.addEventListener("DOMContentLoaded", function () {
    changeLanguage(currentLang);

    const selector = document.getElementById("langSelector");
    if (selector) {
        selector.addEventListener("change", function () {
            changeLanguage(this.value);
        });
    }
});