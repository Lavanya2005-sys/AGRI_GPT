/* AgriGPT - Market Prices Page JavaScript with GPS */

let allPrices = [];
let priceChart = null;
let nearbyMarkets = [];

// Load on page ready
document.addEventListener('DOMContentLoaded', async function () {
    // Check if we already have location
    if (AgriGPTLocation.hasLocation()) {
        console.log('[Market] Using saved location:', AgriGPTLocation.getDisplayName());
        await loadPricesForLocation();
    } else {
        // Show location selector
        showLocationSelector();
    }
});

// Show location selector buttons
function showLocationSelector() {
    const filterGroup = document.getElementById('locationFilterGroup');
    if (filterGroup) {
        filterGroup.innerHTML = `
            <label>📍 Get Market Prices For</label>
            <div style="display:flex;gap:10px;flex-wrap:wrap;">
                <button onclick="handleUseMyLocation()" class="btn btn-primary" style="display:flex;align-items:center;gap:5px;">
                    📍 Use My Location
                </button>
                <button onclick="showCityInput()" class="btn btn-secondary" style="display:flex;align-items:center;gap:5px;">
                    🏙️ Enter City
                </button>
            </div>
            <p style="margin-top:8px;font-size:0.85rem;color:var(--text-muted);">
                Your location will be saved for all features
            </p>
        `;
    }
    
    // Hide market filters until location is set
    const marketFilters = document.getElementById('marketFilters');
    if (marketFilters) marketFilters.style.display = 'none';
    
    // Show status
    updateStatus('📍 Please select your location to see nearby market prices', 'info');
}

// Handle "Use My Location" button
async function handleUseMyLocation() {
    updateStatus('📍 Requesting location permission...', 'info');
    
    try {
        await requestGPSLocation();
        updateStatus('✅ Location found! Loading nearby markets...', 'success');
        await loadPricesForLocation();
    } catch (error) {
        console.error('[Market] GPS Error:', error);
        updateStatus('❌ Could not get GPS. Please enter your city.', 'error');
        showCityInput();
    }
}

// Show city input field
function showCityInput() {
    const filterGroup = document.getElementById('locationFilterGroup');
    if (filterGroup) {
        filterGroup.innerHTML = `
            <label>🏙️ Enter Your City/Market</label>
            <div style="display:flex;gap:10px;">
                <input type="text" id="cityInput" placeholder="e.g., Vellore, Hyderabad" 
                       style="padding:10px;border:1px solid #ccc;border-radius:4px;flex:1;min-width:150px;">
                <button onclick="handleCitySubmit()" class="btn btn-primary">Get Prices</button>
                <button onclick="showLocationSelector()" class="btn btn-secondary">Back</button>
            </div>
        `;
        setTimeout(() => {
            const input = document.getElementById('cityInput');
            if (input) input.focus();
        }, 100);
    }
}

// Handle city submit
async function handleCitySubmit() {
    const cityInput = document.getElementById('cityInput');
    const city = cityInput ? cityInput.value.trim() : '';
    
    if (!city) {
        alert('Please enter a city name');
        return;
    }
    
    AgriGPTLocation.city = city;
    AgriGPTLocation.save();
    
    updateStatus(`📊 Loading market prices for ${city}...`, 'info');
    await loadPricesForLocation(city);
}

// Update status display
function updateStatus(message, type) {
    let statusEl = document.getElementById('locationStatus');
    if (!statusEl) {
        const container = document.querySelector('.page-header');
        if (container) {
            statusEl = document.createElement('div');
            statusEl.id = 'locationStatus';
            statusEl.style.cssText = 'padding:12px 16px;margin:15px 0;border-radius:8px;text-align:center;font-weight:500;';
            container.appendChild(statusEl);
        }
    }
    
    if (statusEl) {
        statusEl.textContent = message;
        if (type === 'success') {
            statusEl.style.background = '#e8f5e9';
            statusEl.style.color = '#2e7d32';
        } else if (type === 'error') {
            statusEl.style.background = '#ffebee';
            statusEl.style.color = '#c62828';
        } else {
            statusEl.style.background = '#e3f2fd';
            statusEl.style.color = '#1565c0';
        }
    }
}

// Load prices for location
async function loadPricesForLocation(city = null) {
    try {
        // Build API URL - always fetch all India markets
        let url = '/api/market-prices';
        const params = new URLSearchParams();
        
        // If city provided, add it as filter
        if (city) {
            params.append('city', city);
            console.log('[Market] Filtering by city:', city);
        }
        
        if (params.toString()) {
            url += '?' + params.toString();
        }
        
        const res = await fetch(url);
        const data = await res.json();
        allPrices = data.prices || [];
        
        // Update UI
        updateLocationDisplay();
        populateFilters();
        renderTable(allPrices);
        renderChart(allPrices.slice(0, 15));
        
        // Show market filters
        const marketFilters = document.getElementById('marketFilters');
        if (marketFilters) marketFilters.style.display = 'block';
        
        // Update status
        const locationName = city || AgriGPTLocation.getDisplayName() || 'All India';
        updateStatus(`📍 Showing market prices for: ${locationName} (${allPrices.length} records)`, 'success');
        
    } catch (e) { 
        console.error('Error loading prices:', e);
        updateStatus('❌ Error loading market prices. Please try again.', 'error');
    }
}

// Update location display
function updateLocationDisplay() {
    const filterGroup = document.getElementById('locationFilterGroup');
    if (filterGroup) {
        const locationName = AgriGPTLocation.getDisplayName();
        filterGroup.innerHTML = `
            <label>📍 Current Location</label>
            <div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;">
                <span style="font-weight:bold;color:#2E7D32;font-size:1.1rem;">${locationName}</span>
                <button onclick="changeLocation()" class="btn btn-secondary" style="padding:6px 12px;font-size:0.85rem;">
                    Change Location
                </button>
            </div>
        `;
    }
}

// Change location
function changeLocation() {
    AgriGPTLocation.clear();
    showLocationSelector();
    
    // Clear table
    const tbody = document.getElementById('priceBody');
    if (tbody) tbody.innerHTML = '';
    
    // Hide market filters
    const marketFilters = document.getElementById('marketFilters');
    if (marketFilters) marketFilters.style.display = 'none';
    
    if (priceChart) {
        priceChart.destroy();
        priceChart = null;
    }
}

function populateFilters() {
    const states = [...new Set(allPrices.map(p => p.state))].sort();
    const markets = [...new Set(allPrices.map(p => p.market))].sort();
    const stateSelect = document.getElementById('stateFilter');
    const marketSelect = document.getElementById('marketFilter');
    
    // Save current selections
    const currentState = stateSelect ? stateSelect.value : '';
    const currentMarket = marketSelect ? marketSelect.value : '';
    
    // Clear and repopulate
    if (stateSelect) {
        stateSelect.innerHTML = '<option value="" data-i18n="all_states">All States</option>';
        states.forEach(s => { 
            const o = document.createElement('option'); 
            o.value = s; 
            o.textContent = s; 
            stateSelect.appendChild(o); 
        });
        stateSelect.value = currentState;
    }
    
    if (marketSelect) {
        marketSelect.innerHTML = '<option value="" data-i18n="all_markets">All Markets</option>';
        markets.forEach(m => { 
            const o = document.createElement('option'); 
            o.value = m; 
            o.textContent = m; 
            marketSelect.appendChild(o); 
        });
        marketSelect.value = currentMarket;
    }
}

function filterPrices() {
    const crop = document.getElementById('cropFilter').value.toLowerCase();
    const state = document.getElementById('stateFilter').value;
    const market = document.getElementById('marketFilter').value;
    let filtered = allPrices;
    if (crop) filtered = filtered.filter(p => p.crop.toLowerCase().includes(crop));
    if (state) filtered = filtered.filter(p => p.state === state);
    if (market) filtered = filtered.filter(p => p.market === market);
    renderTable(filtered);
    renderChart(filtered.slice(0, 15));
}

function renderTable(prices) {
    const tbody = document.getElementById('priceBody');
    if (!prices.length) { 
        tbody.innerHTML = '<tr><td colspan="6" style="text-align:center;padding:24px;color:var(--text-muted);">No prices found. Try different filters.</td></tr>'; 
        return; 
    }
    tbody.innerHTML = prices.map(p => `
        <tr>
            <td><strong>${p.crop}</strong></td>
            <td>${p.market}</td>
            <td>${p.state}</td>
            <td>₹${p.min_price || p.min || 0}</td>
            <td>₹${p.max_price || p.max || 0}</td>
            <td style="font-weight:600;color:var(--primary);">₹${p.modal_price || p.modal || 0}</td>
        </tr>
    `).join('');
}

function renderChart(prices) {
    const ctx = document.getElementById('priceChart');
    if (!ctx) return;
    if (priceChart) priceChart.destroy();
    const labels = prices.map(p => p.crop + ' (' + p.market + ')');
    priceChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [
                { label: 'Min Price', data: prices.map(p => p.min_price || p.min || 0), backgroundColor: 'rgba(129,199,132,0.7)', borderColor: '#81C784', borderWidth: 1 },
                { label: 'Modal Price', data: prices.map(p => p.modal_price || p.modal || 0), backgroundColor: 'rgba(46,125,50,0.7)', borderColor: '#2E7D32', borderWidth: 1 },
                { label: 'Max Price', data: prices.map(p => p.max_price || p.max || 0), backgroundColor: 'rgba(27,94,32,0.7)', borderColor: '#1B5E20', borderWidth: 1 }
            ]
        },
        options: {
            responsive: true,
            plugins: { legend: { position: 'top' }, title: { display: false } },
            scales: { y: { beginAtZero: false, title: { display: true, text: '₹ per Quintal' } }, x: { ticks: { maxRotation: 45 } } }
        }
    });
}
