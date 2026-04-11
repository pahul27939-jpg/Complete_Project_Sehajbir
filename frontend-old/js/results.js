// Updated to use data.verdict and data.threat_score consistently
function renderResults(scanResponse) {
    const { verdict, threat_score: threatScore } = scanResponse; // Removed ai_result

    const container = document.getElementById('results');
    const explanationItems = buildProfessionalExplanationItems(scanResponse);
    const explanationList = explanationItems.map(item => `<li>${item}</li>`).join('');

    if (container) {
        container.innerHTML = `
            <div class="verdict-badge">
                ${renderVerdictBadge(verdict)}
            </div>
            
            <div class="threat-meter">
                <div class="meter-label">
                    <span>Threat Score</span>
                    <span>${threatScore}/100</span>
                </div>
                ${renderThreatMeter(threatScore, verdict)}
            </div>
            
            <div class="channels">
                ${renderMergedClassifierCard(scanResponse)}
            </div>
          
            <div class="explanation">
                <h3>Analysis Details</h3>
                <ul>${explanationList}</ul>
            </div>
        `;

        container.classList.remove('hidden');

        // Animate meters
        animateCountUp(document.querySelector('.meter-label span:last-child'), threatScore);
        animateMeters();
    } else {
        console.error('Results container not found in the DOM.');
    }
}

function calculateVerdictAndScore(scanResponse) {
    const { verdict, threat_score: threatScore } = scanResponse; // Removed ai_result

    let finalVerdict = verdict || 'SAFE';
    let finalThreatScore = threatScore || 0;

    return { finalVerdict, finalThreatScore };
}

/**
 * Calculate classifier probabilities from ML output
 * If the backend returns probabilities, use them; otherwise derive from confidence
 */
function calculateClassifierProbabilities(aiResult) {
    const prediction = aiResult?.prediction || 'Benign';
    const confidence = aiResult?.confidence || 0;
    const probabilities = aiResult?.probabilities || {};
    
    // If we have full probabilities, use them
    if (probabilities.Benign !== undefined && probabilities.Phishing !== undefined && probabilities.Malware !== undefined) {
        return {
            Benign: probabilities.Benign,
            Phishing: probabilities.Phishing,
            Malware: probabilities.Malware
        };
    }
    
    // Otherwise, derive from prediction + confidence
    const remaining = (100 - confidence) / 2;
    const result = {};
    
    if (prediction === 'Benign') {
        result.Benign = confidence;
        result.Phishing = remaining;
        result.Malware = remaining;
    } else if (prediction === 'Phishing') {
        result.Phishing = confidence;
        result.Benign = remaining;
        result.Malware = remaining;
    } else if (prediction === 'Malware') {
        result.Malware = confidence;
        result.Benign = remaining;
        result.Phishing = remaining;
    } else {
        result.Benign = 33.33;
        result.Phishing = 33.33;
        result.Malware = 33.34;
    }
    
    return result;
}

function normalizeProbabilities(probabilities) {
    const benign = Number(probabilities?.Benign || 0);
    const phishing = Number(probabilities?.Phishing || 0);
    const malware = Number(probabilities?.Malware || 0);

    const total = benign + phishing + malware;
    if (total <= 0) {
        return { Benign: 0, Phishing: 0, Malware: 0 };
    }

    return {
        Benign: benign / total,
        Phishing: phishing / total,
        Malware: malware / total
    };
}

function renderVerdictBadge(verdict) {
    const classMap = {
        'SAFE': 'safe',
        'LOW RISK': 'low-risk',
        'SUSPICIOUS': 'suspicious', 
        'PHISHING': 'phishing',
        'MALWARE': 'malware'
    };
    
    const badgeClass = classMap[verdict] || 'safe';
    
    return `<div class="badge ${badgeClass}">${verdict}</div>`;
}

function renderThreatMeter(score, verdict) {
    const classMap = {
        'SAFE': 'safe',
        'LOW RISK': 'low-risk',
        'SUSPICIOUS': 'suspicious',
        'PHISHING': 'phishing', 
        'MALWARE': 'malware'
    };
    
    return `
        <div class="meter-bar">
            <div class="meter-fill ${classMap[verdict] || 'safe'}" style="width: 0%"></div>
        </div>
    `;
}

function renderMergedClassifierCard(scanResponse) {
    const { verdict } = scanResponse;

    // Update the classifier card to reflect the final backend verdict
    return `
        <div class="classifier-card">
            <h3>URL Classifier Intelligence</h3>
            <p>Final Verdict: <span class="verdict-label ${verdict.toLowerCase()}">${verdict}</span></p>
        </div>
    `;
}

function humanizeStatus(status) {
    const statusMap = {
        'ok': 'operational',
        'available': 'operational',
        'unavailable': 'offline',
        'active': 'operational'
    };
    
    const mapped = statusMap[String(status || 'ok').toLowerCase()];
    if (mapped) return mapped;
    
    const value = String(status || 'ok').replace(/_/g, ' ');
    return value.charAt(0).toUpperCase() + value.slice(1);
}

function buildProfessionalExplanationItems(scanResponse) {
    const vt = scanResponse.vt_result || {};
    const gsb = scanResponse.gsb_result || {};

    const verdict = scanResponse.verdict || 'Unknown';
    const threatScore = scanResponse.threat_score || 0;
    const maliciousCount = vt.malicious || 0; // Initialize malicious_count
    const totalEngines = vt.total_engines || 0;
    const statusLine = gsb.is_safe
        ? 'Web safety validation shows no direct threat indicators'
        : 'Web safety validation detected threat indicators';

    return [
        `Final Verdict: ${verdict}`,
        `Threat Score: ${threatScore}/100`,
        `Malicious detections: ${maliciousCount}/${totalEngines}`,
        statusLine
    ];
}

function animateMeters() {
    // Animate threat meter
    const threatFill = document.querySelector('.meter-fill');
    if (threatFill) {
        const score = parseInt(document.querySelector('.meter-label span:last-child').textContent);
        threatFill.style.width = `${score}%`;
    }
    
    // Pills display percentages directly (no animation needed)
    // This function maintains compatibility with any future animation needs
}

function animateCountUp(element, target) {
    let current = 0;
    const increment = target / 50;
    const timer = setInterval(() => {
        current += increment;
        if (current >= target) {
            current = target;
            clearInterval(timer);
        }
        element.textContent = Math.round(current) + '/100';
    }, 20);
}