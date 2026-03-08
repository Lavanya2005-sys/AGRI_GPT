/* AgriGPT - Crop Advisory Page JavaScript */

let cropsData = [];

document.addEventListener('DOMContentLoaded', async function () {
    try {
        const res = await fetch('/api/crops');
        const data = await res.json();
        cropsData = data.crops || [];
        populateCropSelector();
        renderAllCrops();
    } catch (e) { console.error('Error loading crops:', e); }
});

function getCropName(c) {
    if (currentLang === 'hi' && c.name_hi) return c.name_hi;
    if (currentLang === 'te' && c.name_te) return c.name_te;
    return c.name;
}

function populateCropSelector() {
    const select = document.getElementById('cropSelect');
    // Clear existing options except the first one
    while (select.options.length > 1) {
        select.remove(1);
    }
    cropsData.forEach(c => {
        const o = document.createElement('option');
        o.value = c.name;
        o.textContent = getCropName(c) + ' (' + c.category + ')';
        select.appendChild(o);
    });
}

function loadCropInfo() {
    const name = document.getElementById('cropSelect').value;
    const crop = cropsData.find(c => c.name === name);
    if (!crop) return;

    document.getElementById('cropTabs').style.display = 'flex';
    document.getElementById('cropContent').style.display = 'block';
    document.getElementById('allCropsGrid').style.display = 'none';

    const askBtn = document.getElementById('askAiCropBtn');
    askBtn.style.display = 'inline-flex';
    askBtn.onclick = () => { window.location.href = '/chat?q=Tell+me+about+' + encodeURIComponent(crop.name) + '+cultivation'; };

    const cropName = getCropName(crop);
    const overviewText = getTranslation('overview') || 'Overview';
    const bestPracticesText = getTranslation('best_practices') || 'Best Practices';
    const fertilizersText = getTranslation('fertilizers') || 'Fertilizers';
    const pestControlText = getTranslation('pest_control') || 'Pest Control';
    const askAiText = getTranslation('ask_ai') || 'Ask AI';
    
    // Nutrient name translations
    const nutrientNames = {
        nitrogen: getTranslation('nitrogen') || 'Nitrogen',
        phosphorus: getTranslation('phosphorus') || 'Phosphorus',
        potassium: getTranslation('potassium') || 'Potassium'
    };

    // Overview tab
    document.getElementById('tab-overview').innerHTML = `
        <div class="info-card">
            <h3>🌾 ${cropName} ${overviewText}</h3>
            <p><strong>Category:</strong> ${crop.category}</p>
            <p><strong>Season:</strong> ${crop.season}</p>
            <p><strong>Duration:</strong> ${crop.growing_period}</p>
            <p><strong>Climate:</strong> ${crop.climate}</p>
            <p><strong>Water Requirement:</strong> ${crop.water_requirement}</p>
            <p><strong>Expected Yield:</strong> ${crop.yield}</p>
            <p><strong>Suitable Soil:</strong> ${crop.soil_type.join(', ')}</p>
            <p><strong>Major States:</strong> ${crop.major_states.join(', ')}</p>
        </div>
    `;

    // Best Practices tab
    document.getElementById('tab-practices').innerHTML = `
        <div class="info-card">
            <h3>✅ ${bestPracticesText} ${cropName}</h3>
            ${crop.best_practices.map(bp => `<p>✅ ${bp}</p>`).join('')}
        </div>
    `;

    // Fertilizers tab
    const f = crop.fertilizers || {};
    document.getElementById('tab-fertilizers').innerHTML = `
        <div class="info-card">
            <h3>🧪 ${fertilizersText} ${cropName}</h3>
            <table class="data-table" style="margin-top:12px;">
                <thead><tr><th>Nutrient</th><th>Recommendation</th></tr></thead>
                <tbody>
                    <tr><td>${nutrientNames.nitrogen} (N)</td><td>${f.nitrogen || 'N/A'}</td></tr>
                    <tr><td>${nutrientNames.phosphorus} (P)</td><td>${f.phosphorus || 'N/A'}</td></tr>
                    <tr><td>${nutrientNames.potassium} (K)</td><td>${f.potassium || 'N/A'}</td></tr>
                </tbody>
            </table>
        </div>
    `;

    // Pests tab
    document.getElementById('tab-pests').innerHTML = `
        <div class="info-card">
            <h3>🐛 ${pestControlText} ${cropName}</h3>
            <p><strong>Common Pests:</strong></p>
            ${crop.pests.map(p => `<span class="tag">🐛 ${p}</span>`).join('')}
            <p style="margin-top:12px;"><strong>Common Diseases:</strong></p>
            ${crop.diseases.map(d => `<span class="tag">🦠 ${d}</span>`).join('')}
            <p style="margin-top:16px;"><a href="/chat?q=How+to+control+pests+in+${encodeURIComponent(crop.name)}" class="btn btn-secondary" style="font-size:0.85rem;">🤖 ${askAiText} ${pestControlText}</a></p>
        </div>
    `;

    switchTab(document.querySelector('.tab.active'), 'overview');
}

function switchTab(btn, tabName) {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('tab-' + tabName).classList.add('active');
}

function renderAllCrops() {
    const grid = document.getElementById('allCropsGrid');
    grid.innerHTML = cropsData.map(c => {
        const cropName = getCropName(c);
        return `
        <div class="info-card" onclick="document.getElementById('cropSelect').value='${c.name}';loadCropInfo();" style="cursor:pointer;">
            <h3>🌱 ${cropName}</h3>
            <p>${c.category} • ${c.season}</p>
            <span class="tag">${c.growing_period}</span>
            <span class="tag">${c.yield}</span>
        </div>
    `}).join('');
}

// Listen for language changes and refresh the view
document.addEventListener('languageChanged', function() {
    populateCropSelector();
    if (document.getElementById('cropContent').style.display !== 'none') {
        loadCropInfo();
    } else {
        renderAllCrops();
    }
});
