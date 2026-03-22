// AuditOrch — Frontend Logic
// Handles: drag/drop upload, browser audio recording, API calls, results rendering

let contractFile = null;
let audioBlob = null;
let mediaRecorder = null;
let audioChunks = [];
let timerInterval = null;
let timerSeconds = 0;

// ── CONTRACT UPLOAD ──

const uploadZone = document.getElementById('uploadZone');
const contractInput = document.getElementById('contractInput');

uploadZone.addEventListener('dragover', (e) => {
  e.preventDefault();
  uploadZone.classList.add('dragover');
});
uploadZone.addEventListener('dragleave', () => uploadZone.classList.remove('dragover'));
uploadZone.addEventListener('drop', (e) => {
  e.preventDefault();
  uploadZone.classList.remove('dragover');
  const file = e.dataTransfer.files[0];
  if (file && file.name.endsWith('.sol')) loadContract(file);
  else alert('Please upload a .sol Solidity file.');
});
uploadZone.addEventListener('click', () => contractInput.click());
contractInput.addEventListener('change', (e) => {
  if (e.target.files[0]) loadContract(e.target.files[0]);
});

function loadContract(file) {
  contractFile = file;
  document.getElementById('fileName').textContent = file.name;
  document.getElementById('uploadZone').style.display = 'none';
  document.getElementById('fileLoaded').style.display = 'flex';

  const reader = new FileReader();
  reader.onload = (e) => renderCode(e.target.result, file.name, new Set());
  reader.readAsText(file);
}

function removeContract() {
  contractFile = null;
  document.getElementById('uploadZone').style.display = 'block';
  document.getElementById('fileLoaded').style.display = 'none';
  document.getElementById('codeFilename').textContent = 'No contract loaded';
  document.getElementById('codeMeta').textContent = '';
  document.getElementById('codeBody').innerHTML = `
    <div class="code-empty">
      <div class="code-empty-icon">📄</div>
      <div class="code-empty-text">Upload a Solidity contract to view the code</div>
    </div>`;
  contractInput.value = '';
}

function renderCode(content, filename, highlighted) {
  const lines = content.split('\n');
  document.getElementById('codeFilename').textContent = '📄 ' + filename;
  document.getElementById('codeMeta').textContent = lines.length + ' lines · Solidity';

  let html = '';
  lines.forEach((line, i) => {
    const lineNum = i + 1;
    const escaped = line
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
    const isHighlighted = highlighted && highlighted.has(lineNum);
    html += '<div class="code-line' + (isHighlighted ? ' highlight' : '') + '">' +
      '<span class="line-num">' + lineNum + '</span>' +
      '<span class="line-code">' + (escaped || ' ') + '</span>' +
      '</div>';
  });

  document.getElementById('codeBody').innerHTML = html;

  if (highlighted && highlighted.size > 0) {
    setTimeout(() => {
      const first = document.querySelector('.code-line.highlight');
      if (first) first.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }, 200);
  }
}

// ── AUDIO RECORDING ──

async function toggleRecording() {
  if (mediaRecorder && mediaRecorder.state === 'recording') {
    stopRecording();
  } else {
    await startRecording();
  }
}

async function startRecording() {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    audioChunks = [];
    mediaRecorder = new MediaRecorder(stream);

    mediaRecorder.ondataavailable = (e) => {
      if (e.data.size > 0) audioChunks.push(e.data);
    };

    mediaRecorder.onstop = () => {
      audioBlob = new Blob(audioChunks, { type: 'audio/webm' });
      const url = URL.createObjectURL(audioBlob);
      const playback = document.getElementById('audioPlayback');
      playback.src = url;
      playback.style.display = 'block';
      document.getElementById('audioStatus').textContent = '✓ Audio captured — ready to analyse';
      stream.getTracks().forEach(t => t.stop());
    };

    mediaRecorder.start(100);

    const btn = document.getElementById('recordBtn');
    btn.classList.add('recording');
    btn.innerHTML = '<span class="record-dot"></span> Stop Recording';

    timerSeconds = 0;
    document.getElementById('recordTimer').style.display = 'flex';
    timerInterval = setInterval(() => {
      timerSeconds++;
      const m = String(Math.floor(timerSeconds / 60)).padStart(2, '0');
      const s = String(timerSeconds % 60).padStart(2, '0');
      document.getElementById('timerDisplay').textContent = m + ':' + s;
    }, 1000);

  } catch (err) {
    console.error('Microphone error:', err);
    alert('Could not access microphone. Please allow microphone permissions and try again.');
  }
}

function stopRecording() {
  if (mediaRecorder && mediaRecorder.state === 'recording') {
    mediaRecorder.stop();
  }
  clearInterval(timerInterval);
  const btn = document.getElementById('recordBtn');
  btn.classList.remove('recording');
  btn.innerHTML = '<span class="record-dot"></span> Record Again';
  document.getElementById('recordTimer').style.display = 'none';
}

// ── RUN AUDIT ──

async function runAudit() {
  if (!contractFile) {
    alert('Please upload a smart contract first.');
    return;
  }
  if (!audioBlob) {
    alert('Please record your voice notes first.');
    return;
  }

  const btn = document.getElementById('runBtn');
  const btnText = document.getElementById('runBtnText');
  const spinner = document.getElementById('spinner');

  btn.disabled = true;
  btnText.textContent = 'Running pipeline...';
  spinner.style.display = 'block';

  try {
    const formData = new FormData();
    formData.append('contract', contractFile, contractFile.name);
    formData.append('audio', audioBlob, 'recording.webm');

    const response = await fetch('/api/audit', {
      method: 'POST',
      body: formData
    });

    if (!response.ok) {
      const err = await response.json();
      throw new Error(err.error || 'Server error');
    }

    const result = await response.json();

    if (!result || typeof result !== 'object') {
      throw new Error('Invalid response from server');
    }

    renderResults(result);

    // Highlight vulnerable lines in code viewer
    const highlightedLines = new Set(
      (result.vulnerabilities || []).map(v => parseInt(v.line))
    );
    if (result.contract_content) {
      renderCode(result.contract_content, result.contract_name, highlightedLines);
    }

    // Add to history sidebar
    addHistoryItem(result);

  } catch (err) {
    console.error('Audit error:', err);
    alert('Pipeline error: ' + err.message);
  } finally {
    btn.disabled = false;
    btnText.textContent = '▶  INITIALIZE VERIFICATION SEQUENCE';
    spinner.style.display = 'none';
  }
}

// ── RENDER RESULTS ──

function renderResults(r) {
  if (!r) return;

  document.getElementById('resultsEmpty').style.display = 'none';
  document.getElementById('resultsContent').style.display = 'block';

  const sessionId = r.session_id || 'N/A';
  const timestamp = r.timestamp || 'N/A';
  const contractName = r.contract_name || 'N/A';
  const verdict = r.verdict || 'REVIEW REQUIRED';
  const analysis = r.analysis || '';
  const transcript = r.transcript || 'No transcript available';
  const high = r.high || 0;
  const medium = r.medium || 0;
  const low = r.low || 0;
  const total = r.total || 0;
  const vulns = r.vulnerabilities || [];

  // Session info
  document.getElementById('sessionTable').innerHTML =
    '<tr><td>Session ID</td><td>' + sessionId + '</td></tr>' +
    '<tr><td>Timestamp</td><td>' + timestamp + '</td></tr>' +
    '<tr><td>Contract</td><td>' + contractName + '</td></tr>';

  // Metrics
  document.getElementById('metricsRow').innerHTML =
    '<div class="metric-card"><div class="metric-val" style="color:#f87171">' + high + '</div><div class="metric-lbl">High</div></div>' +
    '<div class="metric-card"><div class="metric-val" style="color:#fbbf24">' + medium + '</div><div class="metric-lbl">Med</div></div>' +
    '<div class="metric-card"><div class="metric-val" style="color:#a78bfa">' + low + '</div><div class="metric-lbl">Low</div></div>' +
    '<div class="metric-card"><div class="metric-val" style="color:#e2d9f3">' + total + '</div><div class="metric-lbl">Total</div></div>';

  // Verdict
  let vClass, vIcon;
  if (verdict === 'FALSE POSITIVE') { vClass = 'verdict-fp'; vIcon = '✅'; }
  else if (verdict === 'TRUE POSITIVE') { vClass = 'verdict-tp'; vIcon = '🚨'; }
  else { vClass = 'verdict-review'; vIcon = '⚠️'; }

  const verdictBox = document.getElementById('verdictBox');
  verdictBox.className = 'verdict-box ' + vClass;
  verdictBox.innerHTML =
    '<div class="verdict-icon">' + vIcon + '</div>' +
    '<div class="verdict-text">' + verdict + '</div>' +
    '<div class="verdict-sub">' + analysis + '</div>';

  // Transcript
  document.getElementById('transcriptBox').textContent = '"' + transcript + '"';

  // Findings
  document.getElementById('findingsLabel').textContent = '🔍 Agent A — ' + total + ' Findings';
  let findingsHtml = '';
  vulns.forEach(function(v) {
    const severity = v.severity || 'LOW';
    const ruleId = v.rule_id || 'unknown';
    const line = v.line || 0;
    const desc = (v.description || '').replace(/\n/g, ' ').replace(/\t/g, ' ').substring(0, 150);
    findingsHtml +=
      '<div class="finding-card finding-' + severity + '">' +
      '<div class="finding-rule">' + ruleId + '</div>' +
      '<div class="finding-meta">Line ' + line + ' · ' + severity + '</div>' +
      '<div class="finding-desc">' + desc + '...</div>' +
      '</div>';
  });
  document.getElementById('findingsList').innerHTML = findingsHtml;

  // Downloads
  const reportData = JSON.stringify(r, null, 2);
  document.getElementById('downloadRow').innerHTML =
    '<a class="btn-download" href="/api/report/' + sessionId + '" download="audit_' + sessionId + '.json">⬇ JSON Report</a>' +
    '<button class="btn-download" onclick="downloadTxt(' + JSON.stringify(r).replace(/\\/g, '\\\\').replace(/"/g, '\\"') + ')">⬇ TXT Report</button>';

  // Safer download buttons
  document.getElementById('downloadRow').innerHTML = '';
  const dlRow = document.getElementById('downloadRow');

  const jsonBtn = document.createElement('a');
  jsonBtn.className = 'btn-download';
  jsonBtn.href = '/api/report/' + sessionId;
  jsonBtn.download = 'audit_' + sessionId + '.json';
  jsonBtn.textContent = '⬇ JSON Report';
  dlRow.appendChild(jsonBtn);

  const txtBtn = document.createElement('button');
  txtBtn.className = 'btn-download';
  txtBtn.textContent = '⬇ TXT Report';
  txtBtn.onclick = function() { downloadTxt(r); };
  dlRow.appendChild(txtBtn);
}

function downloadTxt(r) {
  const vulns = r.vulnerabilities || [];
  let txt = 'AUDITORCH SECURITY REPORT\n';
  txt += '==========================\n';
  txt += 'Session: ' + (r.session_id || 'N/A') + '\n';
  txt += 'Time:    ' + (r.timestamp || 'N/A') + '\n';
  txt += 'File:    ' + (r.contract_name || 'N/A') + '\n';
  txt += 'Verdict: ' + (r.verdict || 'N/A') + '\n\n';
  txt += 'AUDITOR TRANSCRIPT:\n' + (r.transcript || 'N/A') + '\n\n';
  txt += 'FINDINGS (' + vulns.length + ' total):\n';
  vulns.forEach(function(v) {
    txt += '\n[' + (v.severity || 'LOW') + '] ' + (v.rule_id || '') + ' — Line ' + (v.line || 0) + '\n';
    txt += ((v.description || '').substring(0, 200)) + '\n';
  });

  const blob = new Blob([txt], { type: 'text/plain' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'audit_' + (r.session_id || 'report') + '.txt';
  a.click();
}

// ── HISTORY ──

function addHistoryItem(r) {
  if (!r) return;
  const list = document.getElementById('historyList');
  const empty = list.querySelector('.history-empty');
  if (empty) empty.remove();

  const verdict = r.verdict || '';
  const badgeClass = verdict === 'FALSE POSITIVE' ? 'badge-fp' : 'badge-tp';
  const badgeText = verdict === 'FALSE POSITIVE' ? 'FP' : 'TP';
  const total = r.total || 0;
  const sessionId = r.session_id || '';

  const item = document.createElement('div');
  item.className = 'hist-item';
  item.innerHTML =
    '<div class="hist-contract">' + (r.contract_name || 'contract') + '</div>' +
    '<div class="hist-time">' + (r.timestamp || '') + '</div>' +
    '<div class="hist-meta">' +
    '<span class="badge ' + badgeClass + '">' + badgeText + '</span>' +
    '<span class="hist-count">' + total + ' findings</span>' +
    '</div>';

  item.onclick = function() { loadHistoryItem(sessionId); };
  list.insertBefore(item, list.firstChild);
}

function loadHistoryItem(sessionId) {
  if (!sessionId) return;
  fetch('/api/report/' + sessionId)
    .then(function(r) { return r.json(); })
    .then(function(data) {
      if (data && !data.error) {
        renderResults(data);
        if (data.contract_content) {
          const highlighted = new Set(
            (data.vulnerabilities || []).map(function(v) { return parseInt(v.line); })
          );
          renderCode(data.contract_content, data.contract_name || 'contract.sol', highlighted);
        }
      }
    })
    .catch(function(err) {
      console.error('History load error:', err);
    });
}