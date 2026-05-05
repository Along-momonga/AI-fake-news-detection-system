// ── Matrix rain ──────────────────────────────────────────────
const canvas = document.getElementById('matrix-canvas');
const ctx    = canvas.getContext('2d');
let cols, drops;

function initMatrix() {
  canvas.width  = window.innerWidth;
  canvas.height = window.innerHeight;
  cols  = Math.floor(canvas.width / 20);
  drops = Array(cols).fill(1);
}

function drawMatrix() {
  ctx.fillStyle = 'rgba(2,10,15,0.05)';
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = '#00fff0';
  ctx.font = '14px Share Tech Mono';
  drops.forEach((y, i) => {
    const char = String.fromCharCode(0x30A0 + Math.random() * 96);
    ctx.fillText(char, i * 20, y * 20);
    if (y * 20 > canvas.height && Math.random() > 0.975) drops[i] = 0;
    drops[i]++;
  });
}

initMatrix();
window.addEventListener('resize', initMatrix);
setInterval(drawMatrix, 50);

// ── Clock ─────────────────────────────────────────────────────
function updateClock() {
  const now = new Date();
  document.getElementById('clock').textContent =
    now.toTimeString().split(' ')[0];
}
updateClock();
setInterval(updateClock, 1000);

// ── Tab switching ─────────────────────────────────────────────
document.querySelectorAll('.tab').forEach(tab => {
  tab.addEventListener('click', () => {
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    tab.classList.add('active');
    document.querySelectorAll('.panel').forEach(p => p.classList.add('hidden'));
    document.getElementById(`panel-${tab.dataset.tab}`).classList.remove('hidden');
    hideResults(); hideError();
  });
});

// ── Char counter ──────────────────────────────────────────────
document.getElementById('news-text').addEventListener('input', function () {
  document.getElementById('char-count').textContent =
    this.value.length.toLocaleString() + ' CHARS';
});

// ── Analyze buttons ───────────────────────────────────────────
document.getElementById('btn-text').addEventListener('click', async () => {
  const text = document.getElementById('news-text').value.trim();
  if (!text) return showError('INPUT STREAM EMPTY. PASTE NEWS TEXT TO PROCEED.');
  await runAnalysis(() =>
    fetch('/analyze', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text })
    })
  );
});

document.getElementById('btn-url').addEventListener('click', async () => {
  const url = document.getElementById('news-url').value.trim();
  if (!url) return showError('TARGET URL EMPTY. ENTER A VALID URL TO PROCEED.');
  const fullUrl = url.startsWith('http') ? url : 'https://' + url;
  await runAnalysis(() =>
    fetch('/analyze-url', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url: fullUrl })
    })
  );
});

document.getElementById('btn-reset').addEventListener('click', () => {
  hideResults(); hideError();
  document.getElementById('news-text').value = '';
  document.getElementById('news-url').value = '';
  document.getElementById('char-count').textContent = '0 CHARS';
  window.scrollTo({ top: 0, behavior: 'smooth' });
});

// ── Core analysis runner ──────────────────────────────────────
async function runAnalysis(fetchFn) {
  hideError(); hideResults(); showLoading(true);
  try {
    const response = await fetchFn();
    const data     = await response.json();
    if (!response.ok) throw new Error(data.detail || 'UNKNOWN SERVER ERROR');
    showResults(data);
  } catch (err) {
    showError(err.message || 'CANNOT CONNECT TO SERVER. ENSURE BACKEND IS RUNNING.');
  } finally {
    showLoading(false);
  }
}

// ── Results renderer ──────────────────────────────────────────
function showResults(data) {
  const verdict    = (data.verdict || 'UNCERTAIN').toUpperCase();
  const confidence = Math.min(100, Math.max(0, data.confidence || 50));
  const cls        = verdict === 'REAL' ? 'real' : verdict === 'FAKE' ? 'fake' : 'uncertain';
  const labels     = { REAL: 'AUTHENTIC', FAKE: 'DISINFORMATION', UNCERTAIN: 'UNVERIFIED' };
  const criteriaKeys = [
    'source_credibility',
    'claim_verifiability',
    'language_neutrality',
    'factual_consistency',
    'context_accuracy'
  ];
  const criteriaLabels = {
    source_credibility: 'Source credibility',
    claim_verifiability: 'Claim verifiability',
    language_neutrality: 'Language neutrality',
    factual_consistency: 'Factual consistency',
    context_accuracy: 'Context accuracy'
  };

  const shortCriteriaLabels = {
    source_credibility: 'Source',
    claim_verifiability: 'Verifiability',
    language_neutrality: 'Neutrality',
    factual_consistency: 'Factual',
    context_accuracy: 'Context'
  };

  const formatScore = (value) => {
    const rounded = Math.round(Number(value) * 100) / 100;
    return Number.isInteger(rounded) ? rounded.toFixed(1) : String(rounded);
  };

  // Verdict
  const vm = document.getElementById('verdict-main');
  vm.textContent = verdict;
  vm.className   = `verdict-main ${cls}`;
  document.getElementById('verdict-sub').textContent =
    `CONSENSUS: ${labels[verdict] || verdict} — ${data.models_used || 3} MODELS ANALYZED`;

  // Color verdict panel top border
  const vp = document.getElementById('verdict-panel');
  const colors = { real: 'var(--green)', fake: 'var(--red)', uncertain: 'var(--amber)' };
  vp.style.setProperty('--vp-color', colors[cls]);
  vp.querySelector('::before');
  vp.style.background = `linear-gradient(135deg, rgba(0,0,0,0) 0%, ${
    cls === 'real'     ? 'rgba(0,255,136,0.04)' :
    cls === 'fake'     ? 'rgba(255,45,85,0.04)'  :
                         'rgba(255,204,0,0.04)'
  } 100%)`;

  // Confidence ring
  const circumference = 314;
  const offset = circumference - (confidence / 100) * circumference;
  const ring   = document.getElementById('ring-fill');
  ring.className = `ring-fill ${cls}`;
  setTimeout(() => { ring.style.strokeDashoffset = offset; }, 100);
  document.getElementById('ring-val').textContent = `${confidence}%`;

  // Model breakdown
  const grid    = document.getElementById('model-grid');
  grid.innerHTML = '';
  (data.model_results || []).forEach(m => {
    const v   = (m.verdict || 'UNCERTAIN').toUpperCase();
    const mc  = v === 'REAL' ? 'real' : v === 'FAKE' ? 'fake' : 'uncertain';
    const conf= m.confidence || 50;
    const modelCriteria = m.criteria || {};
    const card = document.createElement('div');
    card.className = `model-card ${m.success ? mc : ''}`;
    card.innerHTML = `
      <div class="mc-name">⬡ ${m.model_name || 'MODEL'}</div>
      ${m.success ? `
        <div class="mc-verdict ${mc}">${v}</div>
        <div class="mc-conf">CONFIDENCE: ${conf}%</div>
        <ul class="mc-criteria">
          ${criteriaKeys.map(key => {
            const rawScore = Number(modelCriteria[key]);
            const score = Number.isFinite(rawScore)
              ? Math.max(0, Math.min(20, rawScore))
              : 10;
            return `<li><span>${shortCriteriaLabels[key]}</span><strong>${formatScore(score)}/20</strong></li>`;
          }).join('')}
        </ul>
        <div class="mc-bar"><div class="mc-bar-fill ${mc}" style="width:0%" data-width="${conf}"></div></div>
      ` : `
        <div class="mc-failed">MODEL UNAVAILABLE</div>
      `}
    `;
    grid.appendChild(card);
  });

  // Animate model bars after render
  setTimeout(() => {
    document.querySelectorAll('.mc-bar-fill').forEach(bar => {
      bar.style.width = bar.dataset.width + '%';
    });
  }, 200);

  // Disagreement warning
  const warning = document.getElementById('disagreement-warning');
  let highDisagreement = !!data.high_model_disagreement;
  if (!highDisagreement) {
    const verdicts = (data.model_results || [])
      .filter(m => m.success)
      .map(m => (m.verdict || 'UNCERTAIN').toUpperCase());
    highDisagreement = verdicts.includes('REAL') && verdicts.includes('FAKE');
  }
  warning.classList.toggle('hidden', !highDisagreement);

  // Criteria breakdown
  let avgCriteria = data.avg_criteria || null;
  if (!avgCriteria) {
    const successful = (data.model_results || []).filter(m => m.success && m.criteria);
    if (successful.length) {
      avgCriteria = {};
      criteriaKeys.forEach(key => {
        const values = successful.map(m => Number(m.criteria[key] || 0));
        avgCriteria[key] = values.reduce((a, b) => a + b, 0) / values.length;
      });
    }
  }
  if (!avgCriteria) {
    avgCriteria = {
      source_credibility: 0,
      claim_verifiability: 0,
      language_neutrality: 0,
      factual_consistency: 0,
      context_accuracy: 0
    };
  }

  const scoreList = document.getElementById('score-breakdown-list');
  scoreList.innerHTML = '';
  criteriaKeys.forEach(key => {
    const score = Math.max(0, Math.min(20, Number(avgCriteria[key] || 0)));
    const li = document.createElement('li');
    li.textContent = `${criteriaLabels[key]} avg: ${formatScore(score)}/20`;
    scoreList.appendChild(li);
  });

  const computedTotal = criteriaKeys.reduce((sum, key) => sum + Number(avgCriteria[key] || 0), 0);
  const totalScore = Number(data.total_score ?? computedTotal);
  document.getElementById('cred-total').textContent =
    `TOTAL CREDIBILITY SCORE: ${formatScore(totalScore)} / 100`;

  // Scraped title
  const titleEl = document.getElementById('scraped-title');
  if (data.scraped_title) {
    titleEl.textContent = '📡 ' + data.scraped_title;
    titleEl.classList.remove('hidden');
  } else {
    titleEl.classList.add('hidden');
  }

  // Summary
  document.getElementById('summary-text').textContent =
    data.summary || 'No summary available.';

  // Reasons
  const rl = document.getElementById('reasons-list');
  rl.innerHTML = '';
  (data.reasons || []).forEach(r => {
    const li = document.createElement('li');
    li.textContent = r;
    rl.appendChild(li);
  });

  // Flags
  const fl    = document.getElementById('flags-list');
  fl.innerHTML = '';
  const flags  = (data.red_flags || []).filter(f => f && f.trim());
  if (!flags.length) {
    const li = document.createElement('li');
    li.className = 'no-flags';
    li.textContent = 'NO RED FLAGS DETECTED';
    fl.appendChild(li);
  } else {
    flags.forEach(f => {
      const li = document.createElement('li');
      li.textContent = f;
      fl.appendChild(li);
    });
  }

  // Recommendation
  document.getElementById('recommendation-text').textContent =
    data.recommendation || 'Always verify with multiple trusted sources.';

  document.getElementById('results').classList.remove('hidden');
  setTimeout(() => {
    document.getElementById('results').scrollIntoView({ behavior: 'smooth', block: 'start' });
  }, 100);
}

function showLoading(show) {
  document.getElementById('loading').classList.toggle('hidden', !show);
}

function showError(msg) {
  const box = document.getElementById('error-box');
  document.getElementById('error-msg').textContent = msg;
  box.classList.remove('hidden');
}

function hideError()   { document.getElementById('error-box').classList.add('hidden'); }
function hideResults() {
  document.getElementById('results').classList.add('hidden');
  document.getElementById('ring-fill').style.strokeDashoffset = '314';
  document.getElementById('disagreement-warning').classList.add('hidden');
  const scoreList = document.getElementById('score-breakdown-list');
  if (scoreList) scoreList.innerHTML = '';
}

// ── HISTORY ───────────────────────────────────────────────────
async function loadHistory() {
  try {
    const response = await fetch('/history?limit=20');
    const items    = await response.json();
    renderHistory(items);
  } catch (e) {
    console.error('Could not load history:', e);
  }
}

function renderHistory(items) {
  const container = document.getElementById('history-container');
  if (!items || items.length === 0) {
    container.innerHTML = '<div class="history-empty">NO SCANS YET. RUN AN ANALYSIS TO SEE HISTORY.</div>';
    return;
  }

  const list = document.createElement('div');
  list.className = 'history-list';

  items.forEach(item => {
    const v   = (item.verdict || 'UNCERTAIN').toUpperCase();
    const cls = v === 'REAL' ? 'real' : v === 'FAKE' ? 'fake' : 'uncertain';
    const div = document.createElement('div');
    div.className = `history-item ${cls}`;
    div.innerHTML = `
      <div class="hi-left">
        <div class="hi-text">${item.input_text || 'No text'}</div>
        <div class="hi-meta">${item.created_at} &nbsp;|&nbsp; ${item.models_used || 0} MODELS</div>
      </div>
      <div class="hi-right">
        <span class="hi-type">${item.input_type === 'url' ? 'URL' : 'TEXT'}</span>
        <span class="hi-verdict ${cls}">${v}</span>
        <span class="hi-conf">${item.confidence}%</span>
        <button class="hi-delete" onclick="deleteHistoryItem(${item.id}, this)" title="Delete">✕</button>
      </div>
    `;
    list.appendChild(div);
  });

  container.innerHTML = '';
  container.appendChild(list);
}

async function deleteHistoryItem(id, btn) {
  try {
    await fetch(`/history/${id}`, { method: 'DELETE' });
    const item = btn.closest('.history-item');
    item.style.opacity = '0';
    item.style.transition = 'opacity 0.3s';
    setTimeout(() => { item.remove(); checkEmptyHistory(); }, 300);
  } catch (e) {
    console.error('Delete failed:', e);
  }
}

function checkEmptyHistory() {
  const list = document.querySelector('.history-list');
  if (list && list.children.length === 0) {
    document.getElementById('history-container').innerHTML =
      '<div class="history-empty">NO SCANS YET. RUN AN ANALYSIS TO SEE HISTORY.</div>';
  }
}

document.getElementById('btn-clear-history').addEventListener('click', async () => {
  if (!confirm('Clear all scan history?')) return;
  await fetch('/history', { method: 'DELETE' });
  document.getElementById('history-container').innerHTML =
    '<div class="history-empty">NO SCANS YET. RUN AN ANALYSIS TO SEE HISTORY.</div>';
});

// Reload history after every analysis
const _origShowResults = showResults;
showResults = function(data) {
  _origShowResults(data);
  loadHistory();
};

// Load history on page start
loadHistory();
