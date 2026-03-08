/* AgriGPT - Schemes Page JavaScript */

let schemesData = [];

document.addEventListener('DOMContentLoaded', async function () {
    try {
        const res = await fetch('/api/schemes');
        const data = await res.json();
        console.log('[Schemes] Loaded:', data);
        schemesData = data.schemes || [];
        renderSchemes(schemesData);
    } catch (e) { 
        console.error('[Schemes] Error loading schemes:', e);
        const grid = document.getElementById('schemesGrid');
        if (grid) grid.innerHTML = '<p style="text-align:center;color:red;padding:40px;">Failed to load schemes. Please refresh.</p>';
    }
});

// Listen for language changes
document.addEventListener('languageChanged', function() {
    renderSchemes(schemesData);
});

function filterSchemes() {
    const search = document.getElementById('schemeSearch').value.toLowerCase();
    const category = document.getElementById('categoryFilter').value;
    let filtered = schemesData;
    if (search) filtered = filtered.filter(s => s.name.toLowerCase().includes(search) || (s.full_name || '').toLowerCase().includes(search) || (s.description || '').toLowerCase().includes(search));
    if (category) filtered = filtered.filter(s => (s.category || '').toLowerCase() === category.toLowerCase());
    renderSchemes(filtered);
}

function getSchemeName(s) {
    if (currentLang === 'hi' && s.name_hi) return s.name_hi;
    if (currentLang === 'te' && s.name_te) return s.name_te;
    return s.name;
}

function getSchemeDescription(s) {
    // Map scheme names to translation keys
    const descMap = {
        'PM-KISAN': 'direct_income_support',
        'PM Fasal Bima Yojana': 'crop_insurance_desc',
        'Soil Health Card Scheme': 'soil_health_desc',
        'Kisan Credit Card': 'kcc_desc',
        'PM Krishi Sinchai Yojana': 'pmksy_desc',
        'e-NAM': 'enam_desc',
        'Paramparagat Krishi Vikas Yojana': 'pkvy_desc',
        'Agriculture Infrastructure Fund': 'aif_desc',
        'RKVY-RAFTAAR': 'rkvy_desc',
        'Sub-Mission on Agricultural Mechanization': 'smam_desc',
        'National Horticulture Mission': 'nhm_desc',
        'National Food Security Mission': 'nfsm_desc'
    };
    
    const key = descMap[s.name];
    if (key) {
        const translated = getTranslation(key);
        if (translated) return translated;
    }
    return s.description;
}

function getCategoryName(category) {
    const catMap = {
        'Income Support': { hi: 'आय सहायता', te: 'ఆదాయ మద్దతు' },
        'Crop Insurance': { hi: 'फसल बीमा', te: 'పంట బీమా' },
        'Credit': { hi: 'क्रेडिट', te: 'క్రెడిట్' },
        'Irrigation': { hi: 'सिंचाई', te: 'సాగునీరు' },
        'Soil Health': { hi: 'मृदा स्वास्थ्य', te: 'నేల ఆరోగ్యం' },
        'Marketing': { hi: 'विपणन', te: 'మార్కెటింగ్' },
        'Organic Farming': { hi: 'जैविक खेती', te: 'సేంద్రీయ వ్యవసాయం' },
        'Mechanization': { hi: 'यंत्रीकरण', te: 'యంత్రీకరణ' },
        'Infrastructure': { hi: 'बुनियादी ढांचा', te: 'మౌలిక సదుపాయాలు' },
        'Development': { hi: 'विकास', te: 'అభివృద్ధి' },
        'Horticulture': { hi: 'बागवानी', te: 'ఉద్యానవనం' },
        'Production': { hi: 'उत्पादन', te: 'ఉత్పత్తి' }
    };
    if (catMap[category] && catMap[category][currentLang]) {
        return catMap[category][currentLang];
    }
    return category;
}

function renderSchemes(schemes) {
    const grid = document.getElementById('schemesGrid');
    if (!grid) {
        console.error('[Schemes] Grid element not found');
        return;
    }
    const noSchemesText = getTranslation('no_schemes_found') || 'No schemes found.';
    if (!schemes || !schemes.length) { 
        grid.innerHTML = `<p style="text-align:center;color:var(--text-muted);padding:40px;">${noSchemesText}</p>`; 
        return; 
    }
    
    const benefitsText = getTranslation('benefits') || 'Benefits';
    const visitWebsiteText = getTranslation('visit_website') || 'Visit Website';
    const askAiText = getTranslation('ask_ai') || 'Ask AI';
    
    grid.innerHTML = schemes.map(s => {
        const name = getSchemeName(s);
        const category = getCategoryName(s.category);
        const description = getSchemeDescription(s);
        return `
        <div class="info-card">
            <span class="tag">${category || 'General'}</span>
            <h3 style="margin-top:8px;">${name}</h3>
            <p style="font-size:0.85rem;color:var(--text-muted);margin-bottom:4px;"><em>${s.full_name || ''}</em></p>
            <p>${(description || '').slice(0, 150)}...</p>
            <div style="margin-top:12px;">
                <strong>${benefitsText}:</strong>
                ${(s.benefits || []).slice(0, 3).map(b => '<br>💰 ' + b).join('')}
            </div>
            <div style="margin-top:12px;display:flex;gap:8px;flex-wrap:wrap;">
                ${s.website ? `<a href="${s.website}" target="_blank" class="btn btn-primary" style="font-size:0.8rem;padding:6px 12px;">🌐 ${visitWebsiteText}</a>` : ''}
                <a href="/chat?q=Tell+me+about+${encodeURIComponent(s.name)}" class="btn btn-secondary" style="font-size:0.8rem;padding:6px 12px;">🤖 ${askAiText}</a>
            </div>
        </div>
    `}).join('');
}
