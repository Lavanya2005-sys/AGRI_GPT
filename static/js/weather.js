/* AgriGPT - Weather Page JavaScript with Shared GPS */

let weatherData = null;
let forecastChart = null;

// Load on page ready
document.addEventListener('DOMContentLoaded', async function () {
    // Check if we already have location
    if (AgriGPTLocation.hasLocation()) {
        console.log('[Weather] Using saved location:', AgriGPTLocation.getDisplayName());
        await loadWeatherFromGPS(AgriGPTLocation.lat, AgriGPTLocation.lon);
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
            <label>📍 Get Weather For</label>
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
    
    // Show status
    updateStatus('📍 Please select your location to see weather', 'info');
}

// Handle "Use My Location" button
async function handleUseMyLocation() {
    updateStatus('📍 Requesting location permission...', 'info');
    
    try {
        await requestGPSLocation();
        updateStatus('✅ Location found! Loading weather...', 'success');
        await loadWeatherFromGPS(AgriGPTLocation.lat, AgriGPTLocation.lon);
    } catch (error) {
        console.error('[Weather] GPS Error:', error);
        updateStatus('❌ Could not get GPS. Please enter your city.', 'error');
        showCityInput();
    }
}

// Show city input field
function showCityInput() {
    const filterGroup = document.getElementById('locationFilterGroup');
    if (filterGroup) {
        filterGroup.innerHTML = `
            <label>🏙️ Enter Your City/Village</label>
            <div style="display:flex;gap:10px;">
                <input type="text" id="cityInput" placeholder="e.g., Vellore, Hyderabad" 
                       style="padding:10px;border:1px solid #ccc;border-radius:4px;flex:1;min-width:150px;">
                <button onclick="handleCitySubmit()" class="btn btn-primary">Get Weather</button>
                <button onclick="showLocationSelector()" class="btn btn-secondary">Back</button>
            </div>
        `;
        // Focus input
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
    
    updateStatus(`🌤️ Loading weather for ${city}...`, 'info');
    await loadWeatherFromCity(city);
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
        statusEl.className = type;
        
        // Set colors based on type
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

// Load weather from GPS coordinates
async function loadWeatherFromGPS(lat, lon) {
    try {
        const response = await fetch('/weather', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ lat, lon })
        });
        
        const data = await response.json();
        console.log('[Weather] API Response:', data);
        
        if (data.error) {
            updateStatus('❌ ' + data.error, 'error');
            return;
        }
        
        // Save city name from response
        if (data.location && data.location.city) {
            AgriGPTLocation.city = data.location.city;
            AgriGPTLocation.save();
        }
        
        renderWeatherData(data);
    } catch (error) {
        console.error('[Weather] Fetch error:', error);
        updateStatus('❌ Failed to load weather. Please try again.', 'error');
    }
}

// Load weather from city name
async function loadWeatherFromCity(city) {
    try {
        const response = await fetch('/weather', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ city })
        });
        
        const data = await response.json();
        
        if (data.error) {
            updateStatus('❌ ' + data.error, 'error');
            return;
        }
        
        renderWeatherData(data);
    } catch (error) {
        updateStatus('❌ Failed to load weather. Please try again.', 'error');
    }
}

// Render weather data
function renderWeatherData(data) {
    weatherData = data;
    const location = data.location || {};
    const current = data.current || {};
    const forecast = data.forecast || [];
    
    const locationName = location.city || AgriGPTLocation.city || 'Unknown Location';
    
    // Update status with location
    updateStatus(`📍 Weather for: ${locationName}`, 'success');
    
    // Update filter bar to show current location with change button
    const filterGroup = document.getElementById('locationFilterGroup');
    if (filterGroup) {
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
    
    // Render weather cards
    const weatherCards = document.getElementById('weatherCards');
    if (weatherCards) {
        const condition = current.description || 'Clear';
        const conditionEmoji = getWeatherEmoji(current.main || 'Clear');
        
        weatherCards.innerHTML = `
            <div class="weather-card" style="border-left:4px solid #ff9800;">
                <div class="icon">${conditionEmoji}</div>
                <div class="value">${condition}</div>
                <div class="label">Condition</div>
            </div>
            <div class="weather-card" style="border-left:4px solid #f44336;">
                <div class="icon">🌡️</div>
                <div class="value">${Math.round(current.temperature || 0)}°C</div>
                <div class="label">Temperature</div>
            </div>
            <div class="weather-card" style="border-left:4px solid #ff5722;">
                <div class="icon">🤒</div>
                <div class="value">${Math.round(current.feels_like || 0)}°C</div>
                <div class="label">Feels Like</div>
            </div>
            <div class="weather-card" style="border-left:4px solid #2196f3;">
                <div class="icon">💧</div>
                <div class="value">${current.humidity || 0}%</div>
                <div class="label">Humidity</div>
            </div>
            <div class="weather-card" style="border-left:4px solid #4caf50;">
                <div class="icon">🌧️</div>
                <div class="value">${current.rain_1h || 0} mm</div>
                <div class="label">Rain (1h)</div>
            </div>
            <div class="weather-card" style="border-left:4px solid #9c27b0;">
                <div class="icon">💨</div>
                <div class="value">${current.wind_speed || 0} m/s</div>
                <div class="label">Wind Speed</div>
            </div>
        `;
    }
    
    // Update advisory
    updateAdvisory(current);
    
    // Render forecast chart
    renderForecastChart(forecast);
}

// Get weather emoji based on condition
function getWeatherEmoji(condition) {
    const map = {
        'Clear': '☀️',
        'Clouds': '☁️',
        'Rain': '🌧️',
        'Drizzle': '🌦️',
        'Thunderstorm': '⛈️',
        'Snow': '🌨️',
        'Mist': '🌫️',
        'Fog': '🌫️',
        'Haze': '🌫️'
    };
    return map[condition] || '🌤️';
}

// Update advisory based on weather
function updateAdvisory(current) {
    const advisoryText = document.getElementById('advisoryText');
    if (!advisoryText) return;
    
    const temp = current.temperature || 25;
    const humidity = current.humidity || 50;
    const rain = current.rain_1h || 0;
    const condition = current.main || 'Clear';
    
    let advisory = '<ul style="margin:0;padding-left:20px;">';
    
    // Temperature advice
    if (temp > 35) {
        advisory += '<li>🔥 <strong>Heat Alert:</strong> Increase irrigation, provide shade for sensitive crops</li>';
    } else if (temp < 15) {
        advisory += '<li>❄️ <strong>Cold Warning:</strong> Protect crops from frost damage</li>';
    } else {
        advisory += '<li>✅ <strong>Temperature:</strong> Favorable for most crops</li>';
    }
    
    // Humidity advice
    if (humidity > 80) {
        advisory += '<li>💧 <strong>High Humidity:</strong> Monitor for fungal diseases and pests</li>';
    } else if (humidity < 40) {
        advisory += '<li>🏜️ <strong>Low Humidity:</strong> Check for mite infestations, increase irrigation</li>';
    }
    
    // Rain advice
    if (rain > 5) {
        advisory += '<li>🌧️ <strong>Rain Alert:</strong> Avoid spraying, postpone field operations</li>';
    } else if (rain > 0) {
        advisory += '<li>🌦️ <strong>Light Rain:</strong> Good for crops, avoid pesticide application</li>';
    } else if (condition === 'Clear' && temp > 30) {
        advisory += '<li>☀️ <strong>Dry Conditions:</strong> Plan irrigation, check soil moisture</li>';
    }
    
    advisory += '</ul>';
    advisoryText.innerHTML = advisory;
}

// Render forecast chart
function renderForecastChart(forecast) {
    const ctx = document.getElementById('forecastChart');
    if (!ctx) return;
    
    if (forecastChart) forecastChart.destroy();
    
    if (!forecast || forecast.length === 0) {
        ctx.parentElement.innerHTML = '<p style="text-align:center;padding:20px;">No forecast data available</p>';
        return;
    }
    
    // Get next 5 forecasts
    const forecasts = forecast.slice(0, 5);
    const temps = forecasts.map(f => f.temperature || 25);
    const labels = forecasts.map((f, i) => {
        if (f.datetime) {
            const date = new Date(f.datetime);
            return date.toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' });
        }
        return `Day ${i + 1}`;
    });
    const rainChances = forecasts.map(f => f.rain_chance || 0);
    
    forecastChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Temperature (°C)',
                data: temps,
                backgroundColor: 'rgba(46,125,50,0.7)',
                borderColor: '#2E7D32',
                borderWidth: 1,
                yAxisID: 'y',
                order: 2
            }, {
                label: 'Rain Chance (%)',
                data: rainChances,
                backgroundColor: 'rgba(25,118,210,0.5)',
                borderColor: '#1976D2',
                borderWidth: 1,
                type: 'line',
                fill: false,
                tension: 0.4,
                pointRadius: 5,
                yAxisID: 'y1',
                order: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: {
                mode: 'index',
                intersect: false,
            },
            plugins: {
                legend: { 
                    display: true,
                    position: 'top'
                },
                title: {
                    display: true,
                    text: '5-Day Temperature & Rain Forecast',
                    font: { size: 14 }
                }
            },
            scales: {
                y: {
                    type: 'linear',
                    display: true,
                    position: 'left',
                    title: { display: true, text: 'Temperature (°C)' },
                    grid: { color: 'rgba(0,0,0,0.1)' }
                },
                y1: {
                    type: 'linear',
                    display: true,
                    position: 'right',
                    title: { display: true, text: 'Rain Chance (%)' },
                    min: 0,
                    max: 100,
                    grid: { drawOnChartArea: false }
                }
            }
        }
    });
}

// Change location
function changeLocation() {
    AgriGPTLocation.clear();
    showLocationSelector();
    
    // Clear weather display
    const weatherCards = document.getElementById('weatherCards');
    if (weatherCards) weatherCards.innerHTML = '';
    
    const advisoryText = document.getElementById('advisoryText');
    if (advisoryText) advisoryText.innerHTML = 'Select a location to see the advisory.';
    
    if (forecastChart) {
        forecastChart.destroy();
        forecastChart = null;
    }
}
