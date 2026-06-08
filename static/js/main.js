const API = { status: '/api/status', predict: '/api/predict', report: '/api/report' };

let lastResult = null;
let lastImagePath = null;

// ── Init ──────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  checkStatus();
  setupUpload();
  document.getElementById('btnAnalyze').addEventListener('click', analyze);
  document.getElementById('btnReport').addEventListener('click', downloadReport);
});

// ── Status ────────────────────────────────────────────────────────────────────
async function checkStatus() {
  const pill = document.getElementById('statusPill');
  try {
    const res  = await fetch(API.status);
    const data = await res.json();
    if (data.model_ready) {
      pill.className = 'status-pill ready';
      pill.innerHTML = '<span class="dot"></span> Model Ready';
    } else {
      pill.className = 'status-pill error';
      pill.innerHTML = '<span class="dot"></span> Model Not Found';
      toast(data.message, 'error');
    }
  } catch {
    pill.className = 'status-pill error';
    pill.innerHTML = '<span class="dot"></span> Server Error';
  }
}

// ── Upload ────────────────────────────────────────────────────────────────────
function setupUpload() {
  const zone  = document.getElementById('uploadZone');
  const input = document.getElementById('fileInput');

  zone.addEventListener('dragover', e => { e.preventDefault(); zone.classList.add('drag-over'); });
  zone.addEventListener('dragleave', () => zone.classList.remove('drag-over'));
  zone.addEventListener('drop', e => {
    e.preventDefault();
    zone.classList.remove('drag-over');
    if (e.dataTransfer.files[0]) setFile(e.dataTransfer.files[0]);
  });
  input.addEventListener('change', () => { if (input.files[0]) setFile(input.files[0]); });
}

function setFile(file) {
  const preview = document.getElementById('previewWrap');
  const img     = document.getElementById('previewImg');
  const name    = document.getElementById('previewName');

  const reader = new FileReader();
  reader.onload = e => {
    img.src = e.target.result;
    name.textContent = file.name;
    preview.style.display = 'block';
  };
  reader.readAsDataURL(file);

  document.getElementById('btnAnalyze').disabled = false;
  document.getElementById('resultCard').style.display = 'none';
}

// ── Analyze ───────────────────────────────────────────────────────────────────
async function analyze() {
  const input = document.getElementById('fileInput');
  if (!input.files[0]) return;

  const btn = document.getElementById('btnAnalyze');
  btn.disabled = true;
  showProgress('Uploading image…', 15);

  const formData = new FormData();
  formData.append('image', input.files[0]);

  try {
    showProgress('Running AI model…', 40);
    const res  = await fetch(API.predict, { method: 'POST', body: formData });
    showProgress('Generating Grad-CAM…', 70);
    const data = await res.json();
    showProgress('Preparing results…', 90);

    await sleep(400);
    hideProgress();

    if (data.success) {
      lastResult    = data;
      lastImagePath = data.image_path;
      showResult(data);
      toast('Analysis complete!', 'success');
    } else {
      toast(data.error, 'error');
    }
  } catch (e) {
    hideProgress();
    toast('Analysis failed. Check server.', 'error');
  } finally {
    btn.disabled = false;
  }
}

// ── Show Result ───────────────────────────────────────────────────────────────
function showResult(data) {
  const card = document.getElementById('resultCard');
  card.style.display = 'block';

  // Diagnosis
  document.getElementById('diagnosisLabel').textContent = data.full_name;
  document.getElementById('diagnosisLabel').style.color = data.color;
  document.getElementById('confidenceText').textContent = `${data.confidence}%`;
  document.getElementById('confidenceBarFill').style.width = `${data.confidence}%`;
  document.getElementById('confidenceBarFill').style.background = data.color;
  document.getElementById('diagnosisDesc').textContent = data.description;

  // Severity badge
  const badge = document.getElementById('severityBadge');
  badge.textContent = `Severity: ${data.severity}`;
  badge.className = `severity-badge severity-${data.severity.toLowerCase()}`;

  // Images
  document.getElementById('originalImg').src   = data.image_path;
  document.getElementById('gradcamImg').src     = data.gradcam_url + '?t=' + Date.now();

  // Probabilities
  const list = document.getElementById('probsList');
  list.innerHTML = '';
  const sorted = Object.entries(data.all_probs).sort((a, b) => b[1] - a[1]);
  const barColors = ['#3498db', '#e74c3c', '#f39c12', '#27ae60', '#9b59b6'];

  sorted.forEach(([cls, prob], i) => {
    const item = document.createElement('div');
    item.className = 'prob-item';
    item.innerHTML = `
      <div class="prob-name">${cls}</div>
      <div class="prob-bar-wrap">
        <div class="prob-bar-fill" style="width:${prob}%;background:${barColors[i % barColors.length]}"></div>
      </div>
      <div class="prob-value">${prob.toFixed(1)}%</div>`;
    list.appendChild(item);
  });

  card.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// ── Report ────────────────────────────────────────────────────────────────────
async function downloadReport() {
  if (!lastResult) return;

  toast('Generating PDF report…', 'info');
  try {
    const payload = { ...lastResult, image_path: lastImagePath };
    const res = await fetch(API.report, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    if (!res.ok) throw new Error('Failed');

    const blob = await res.blob();
    const url  = URL.createObjectURL(blob);
    const a    = document.createElement('a');
    a.href     = url;
    a.download = 'MediVision_Report.pdf';
    a.click();
    URL.revokeObjectURL(url);
    toast('Report downloaded!', 'success');
  } catch {
    toast('Report generation failed.', 'error');
  }
}

// ── Helpers ───────────────────────────────────────────────────────────────────
function showProgress(label, pct) {
  const wrap = document.getElementById('progressWrap');
  wrap.classList.add('active');
  document.getElementById('progressFill').style.width  = pct + '%';
  document.getElementById('progressLabel').textContent = label;
}
function hideProgress() {
  document.getElementById('progressWrap').classList.remove('active');
  document.getElementById('progressFill').style.width = '0%';
}
function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }
function toast(msg, type = 'info') {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.className   = 'toast ' + type;
  setTimeout(() => { el.className = 'toast'; }, 4000);
}
