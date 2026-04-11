// Main app logic
document.addEventListener('DOMContentLoaded', initApp);

function initApp() {
    const urlForm = document.getElementById('scanForm');
    const emailForm = document.getElementById('emailForm');
    const clearBtn = document.getElementById('clearHistory');

    document.getElementById('tabUrl').addEventListener('click', () => switchMode('url'));
    document.getElementById('tabEmail').addEventListener('click', () => switchMode('email'));

    urlForm.addEventListener('submit', handleURLScan);
    emailForm.addEventListener('submit', handleEmailScan);
    clearBtn.addEventListener('click', handleClearHistory);

    loadHistory();
}

function switchMode(mode) {
    const urlTab = document.getElementById('tabUrl');
    const emailTab = document.getElementById('tabEmail');
    const urlPanel = document.getElementById('urlPanel');
    const emailPanel = document.getElementById('emailPanel');

    if (mode === 'url') {
        urlTab.classList.add('active');
        emailTab.classList.remove('active');
        urlPanel.classList.add('active');
        urlPanel.classList.remove('hidden');
        emailPanel.classList.add('hidden');
        emailPanel.classList.remove('active');
    } else {
        emailTab.classList.add('active');
        urlTab.classList.remove('active');
        emailPanel.classList.add('active');
        emailPanel.classList.remove('hidden');
        urlPanel.classList.add('hidden');
        urlPanel.classList.remove('active');
    }
}

async function handleURLScan(e) {
    e.preventDefault();
    const url = document.getElementById('url').value;

    if (!validateURL(url)) {
        return;
    }

    showLoadingScreen();
    
    try {
        const [result] = await Promise.all([
            scanUrl(url),
            delayMs(2500)  // Minimum 2.5 second display
        ]);
        
        hideLoadingScreen();
        renderResults(result);
        loadHistory();
    } catch (error) {
        hideLoadingScreen();
        showError('Scan failed: ' + error.message);
    }
}

async function handleEmailScan(e) {
    e.preventDefault();

    const sender = document.getElementById('sender').value;
    const subject = document.getElementById('subject').value;
    const body = document.getElementById('body').value;

    if (!sender || !subject || !body) {
        showError('Please fill in sender, subject, and body fields.');
        return;
    }

    showLoadingScreen();

    try {
        const [result] = await Promise.all([
            scanEmail(sender, subject, body),
            delayMs(2500)  // Minimum 2.5 second display
        ]);
        
        hideLoadingScreen();
        renderEmailResults(result);
        loadHistory();
    } catch (error) {
        hideLoadingScreen();
        showError('Email scan failed: ' + error.message);
    }
}

function validateURL(url) {
    try {
        new URL(url);
        return true;
    } catch {
        showError('Please enter a valid URL');
        return false;
    }
}

function showLoadingScreen() {
    const overlay = document.getElementById('loadingOverlay');
    overlay.classList.remove('hidden');
    document.querySelectorAll('button').forEach(btn => (btn.disabled = true));
}

function hideLoadingScreen() {
    const overlay = document.getElementById('loadingOverlay');
    overlay.classList.add('hidden');
    document.querySelectorAll('button').forEach(btn => (btn.disabled = false));
}

function delayMs(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

function showError(message) {
    alert(message);
}

async function handleClearHistory() {
    if (confirm('Clear all scan history?')) {
        await clearHistory();
        loadHistory();
    }
}

async function loadHistory() {
    try {
        const history = await getHistory();
        renderScanHistory(history);
    } catch (error) {
        console.error('Failed to load history:', error);
    }
}

function renderScanHistory(scans) {
    const container = document.getElementById('historyList');
    container.innerHTML = '';

    if (!scans || scans.length === 0) {
        container.innerHTML = '<p style="color: var(--text-secondary); text-align: center; padding: 20px 0; font-size: 13px;">No scans yet</p>';
        return;
    }

    scans.slice(-10).reverse().forEach(scan => {
        const item = document.createElement('div');
        item.className = 'history-item';
        item.onclick = () => {
            if (scan.scan_type === 'email') {
                renderEmailResults(scan);
            } else {
                renderResults(scan);
            }
        };

        const title = scan.scan_type === 'email' ? scan.sender : scan.url;

        item.innerHTML = `
            <div class="history-url">${title}</div>
            <div class="history-verdict ${scan.verdict.toLowerCase().replace(/\s/g, '-')}">${scan.verdict}</div>
            <div class="history-time">${formatTimestamp(scan.timestamp)}</div>
        `;

        container.appendChild(item);
    });
}

function formatTimestamp(iso) {
    const date = new Date(iso);
    const now = new Date();
    const diff = now - date;
    
    const minutes = Math.floor(diff / 60000);
    if (minutes < 1) return 'Just now';
    if (minutes < 60) return `${minutes}m ago`;
    
    const hours = Math.floor(minutes / 60);
    if (hours < 24) return `${hours}h ago`;
    
    const days = Math.floor(hours / 24);
    return `${days}d ago`;
}

function switchMode(mode) {
    // Remove active class from all tabs
    document.querySelectorAll('.tab').forEach(tab => tab.classList.remove('active'));
    
    // Hide all panels
    document.querySelectorAll('.mode-panel').forEach(panel => panel.classList.add('hidden'));
    
    if (mode === 'url') {
        document.getElementById('tabUrl').classList.add('active');
        document.getElementById('urlPanel').classList.remove('hidden');
    } else if (mode === 'email') {
        document.getElementById('tabEmail').classList.add('active');
        document.getElementById('emailPanel').classList.remove('hidden');
    }
}