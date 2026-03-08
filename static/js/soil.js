/* AgriGPT - Soil Health Page JavaScript */

let soilData = [];

document.addEventListener('DOMContentLoaded', async function () {
    try {
        const res = await fetch('/api/soil');
        const data = await res.json();
        soilData = data.soil_types || [];
        populateSoilSelector();
        renderAllSoils();
    } catch (e) { console.error('Error loading soil data:', e); }
});

function getSoilName(s) {
    if (currentLang === 'hi' && s.name_hi) return s.name_hi;
    if (currentLang === 'te' && s.name_te) return s.name_te;
    return s.name;
}

function populateSoilSelector() {
    const select = document.getElementById('soilSelect');
    // Clear existing options except the first one
    while (select.options.length > 1) {
        select.remove(1);
    }
    soilData.forEach(s => {
        const o = document.createElement('option');
        o.value = s.name;
        o.textContent = getSoilName(s);
        select.appendChild(o);
    });
}

function loadSoilInfo() {
    const name = document.getElementById('soilSelect').value;
    const soil = soilData.find(s => s.name === name);
    if (!soil) return;

    document.getElementById('soilContent').style.display = 'block';
    document.getElementById('allSoilsGrid').style.display = 'none';

    const nutrients = soil.nutrients || {};
    const soilName = getSoilName(soil);
    
    // Get translations
    const colorText = getTranslation('color') || 'Color';
    const phRangeText = getTranslation('ph_range') || 'pH Range';
    const foundInText = getTranslation('found_in') || 'Found in';
    const regionsText = getTranslation('regions') || 'Regions';
    const nutrientProfileText = getTranslation('nutrient_profile') || 'Nutrient Profile';
    const suitableCropsText = getTranslation('suitable_crops') || 'Suitable Crops';
    const fertilizerRecText = getTranslation('fertilizer_recommendations') || 'Fertilizer Recommendations';
    const managementText = getTranslation('management') || 'Soil Management Tips';
    const askAiText = getTranslation('ask_ai') || 'Ask AI';
    const levelText = getTranslation('level') || 'Level';
    
    // Nutrient name translations
    const nutrientNames = {
        nitrogen: getTranslation('nitrogen') || 'Nitrogen',
        phosphorus: getTranslation('phosphorus') || 'Phosphorus',
        potassium: getTranslation('potassium') || 'Potassium',
        organic_matter: getTranslation('organic_matter') || 'Organic Matter'
    };
    
    document.getElementById('soilDetails').innerHTML = `
        <div class="info-card" style="margin-bottom:20px;">
            <h3>🏔️ ${soilName}</h3>
            <p>${soil.description}</p>
            <p style="margin-top:12px;"><strong>${colorText}:</strong> ${soil.color}</p>
            <p><strong>${phRangeText}:</strong> ${soil.ph_range}</p>
            <p><strong>${foundInText}:</strong> ${soil.states.join(', ')}</p>
            <p><strong>${regionsText}:</strong> ${(soil.regions || []).join(', ')}</p>
        </div>
        <div class="cards-grid" style="grid-template-columns:1fr 1fr;">
            <div class="info-card">
                <h3>📊 ${nutrientProfileText}</h3>
                <table class="data-table">
                    <thead><tr><th>${getTranslation('nutrient') || 'Nutrient'}</th><th>${levelText}</th></tr></thead>
                    <tbody>${Object.entries(nutrients).map(([k, v]) => `<tr><td>${nutrientNames[k] || k.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}</td><td>${v}</td></tr>`).join('')}</tbody>
                </table>
            </div>
            <div class="info-card">
                <h3>🌱 ${suitableCropsText}</h3>
                ${soil.suitable_crops.map(c => `<span class="tag">🌾 ${c}</span>`).join('')}
            </div>
        </div>
        <div class="info-card" style="margin-top:20px;">
            <h3>🧪 ${fertilizerRecText}</h3>
            ${(soil.fertilizer_recommendations || []).map(r => `<p>✅ ${r}</p>`).join('')}
        </div>
        <div class="info-card" style="margin-top:20px;">
            <h3>🔧 ${managementText}</h3>
            ${(soil.management || []).map(m => `<p>🛠️ ${m}</p>`).join('')}
        </div>
        <div style="margin-top:20px;text-align:center;">
            <a href="/chat?q=Tell+me+about+${encodeURIComponent(soil.name)}" class="btn btn-primary">🤖 ${askAiText} ${soilName}</a>
        </div>
    `;
}

function renderAllSoils() {
    const grid = document.getElementById('allSoilsGrid');
    grid.innerHTML = soilData.map(s => {
        const soilName = getSoilName(s);
        return `
        <div class="info-card" onclick="document.getElementById('soilSelect').value='${s.name}';loadSoilInfo();" style="cursor:pointer;">
            <h3>🏔️ ${soilName}</h3>
            <p>${(s.description || '').slice(0, 100)}...</p>
            <div style="margin-top:8px;">${s.suitable_crops.slice(0, 4).map(c => `<span class="tag">${c}</span>`).join('')}</div>
        </div>
    `}).join('');
}

// Listen for language changes and refresh the view
document.addEventListener('languageChanged', function() {
    populateSoilSelector();
    if (document.getElementById('soilContent').style.display !== 'none') {
        loadSoilInfo();
    } else {
        renderAllSoils();
    }
});
