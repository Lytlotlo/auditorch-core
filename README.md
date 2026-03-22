# AuditOrch

> **AI-Powered Smart Contract Security Assistant**  
> CM3020 Artificial Intelligence · University of London · 2026

[![Python](https://img.shields.io/badge/Python-3.10+-7C3AED?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.x-7C3AED?style=flat-square&logo=flask&logoColor=white)](https://flask.palletsprojects.com)
[![Slither](https://img.shields.io/badge/Slither-0.10-6D28D9?style=flat-square)](https://github.com/crytic/slither)
[![Whisper](https://img.shields.io/badge/OpenAI_Whisper-base.en-6D28D9?style=flat-square)](https://github.com/openai/whisper)
[![Claude](https://img.shields.io/badge/Claude_Sonnet-API-6D28D9?style=flat-square)](https://anthropic.com)
[![License](https://img.shields.io/badge/License-MIT-9CA3AF?style=flat-square)](LICENSE)

---

## Overview

AuditOrch is a multi-agent security pipeline that addresses a fundamental gap in smart contract auditing — the **Semantic Gap** between what automated tools detect syntactically and what human auditors understand about a contract's intended behaviour.

Current tools like Slither produce up to **80% false positives** because they have no mechanism to ingest auditor intent. AuditOrch solves this by introducing **live auditor voice** as a first-class data signal in the verification loop.

The auditor speaks their contextual observations while reviewing the code. Three specialised AI agents process the contract and the voice note in parallel, then synthesise a classified verdict that accounts for both the code's syntax and the auditor's declared intent.

---

## How It Works

```
┌────────────────────────────────────────────────────────┐
│                    STEP 1: INPUT                       │
│     SmartContract.sol    +    VoiceNote.webm           │
└──────────────────┬─────────────────┬───────────────────┘
                   │ asyncio.gather() │
                   ▼                 ▼
     ┌─────────────────┐   ┌─────────────────┐
     │   AGENT A       │   │   AGENT B       │
     │  Slither        │   │  Whisper ASR    │
     │  Static Scanner │   │  Audio Listener │
     └────────┬────────┘   └────────┬────────┘
              │ List[Vulnerability]  │ transcript: str
              └──────────┬──────────┘
                         ▼
              ┌─────────────────────┐
              │      AGENT C        │
              │  Claude Sonnet API  │
              │  Chain-of-Thought   │
              │  Reasoning Judge    │
              └──────────┬──────────┘
                         │ FinalReport (Pydantic)
                         ▼
              ┌─────────────────────┐
              │      OUTPUT         │
              │  TRUE POSITIVE  🚨  │
              │  FALSE POSITIVE ✅  │
              │  REVIEW REQUIRED ⚠️ │
              └─────────────────────┘
```

### The Three Agents

| Agent | Model | Domain | Role |
|-------|-------|--------|------|
| **Agent A — The Scanner** | Slither v0.10 | Solidity Code | Deterministic AST-based vulnerability detection |
| **Agent B — The Listener** | OpenAI Whisper base.en | Audio/Speech | Live transcription of auditor voice notes |
| **Agent C — The Judge** | Claude Sonnet API | Natural Language | Chain-of-Thought verdict classification |

---

## Key Features

- **Live browser audio recording** — no external software required
- **Drag-and-drop contract upload** with syntax-highlighted code viewer
- **Vulnerable line highlighting** — affected lines turn red after scan
- **Severity metric dashboard** — High / Medium / Low / Total breakdown
- **Persistent audit history** — all sessions saved and reloadable
- ⬇**Downloadable reports** — JSON and plain-text formats
- **Asynchronous pipeline** — Agent A and B run in parallel
  - Sequential: `T = T_scan + T_audio = 18.2s`
  - Parallel: `T = max(T_scan, T_audio) = 15.1s` (**17% faster**)

---

## Project Structure

```
auditorch-core/
│
├── app.py                    # Flask server — routes, API endpoints, history
│
├── src/
│   ├── __init__.py
│   ├── models.py             # Pydantic data models (Vulnerability, FinalReport)
│   ├── pipeline.py           # AuditPipeline — asyncio orchestrator
│   ├── storage.py            # Audit history persistence (pickle)
│   └── agents/
│       ├── __init__.py
│       ├── scanner.py        # Agent A — Slither subprocess wrapper
│       ├── listener.py       # Agent B — Whisper ASR transcription
│       └── judge.py          # Agent C — Claude API Chain-of-Thought judge
│
├── templates/
│   └── index.html            # Single-page dashboard template
│
├── static/
│   ├── style.css             # Light theme with purple accents
│   └── main.js               # Frontend: upload, recording, API calls, DOM rendering
│
├── contracts/
│   └── Vault.sol             # Test contract (known reentrancy vulnerability)
│
├── uploads/                  # Temporary contract file storage
├── notes/                    # Temporary audio file storage
├── reports/                  # Saved JSON audit reports
├── requirements.txt
└── README.md
```

---

## Installation

### Prerequisites

- Python 3.10+
- Node.js (for solc-select)
- A modern web browser (Chrome, Firefox, Edge)
- Anthropic API key

### 1. Clone the repository

```bash
git clone https://github.com/220312949/auditorch-core.git
cd auditorch-core
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate        # Linux/macOS
# venv\Scripts\activate         # Windows
```

### 3. Install Python dependencies

```bash
pip install flask
pip install slither-analyzer
pip install openai-whisper
pip install pydantic
pip install requests
```

> **Note on Whisper:** If you encounter CUDA kernel errors, this is a GPU driver compatibility issue. The system handles this automatically by forcing CPU inference. No action required.

### 4. Install the Solidity compiler

```bash
pip install solc-select
solc-select install 0.8.0
solc-select use 0.8.0
```

### 5. Set your Anthropic API key

```bash
export ANTHROPIC_API_KEY=your_api_key_here
```

Or create a `.env` file:

```
ANTHROPIC_API_KEY=your_api_key_here
```

> **Privacy note:** The Claude API transmits vulnerability descriptions and voice transcripts to Anthropic's servers. No raw source code is transmitted. For NDA-bound professional use, replace Agent C with a local Llama 3 instance via Ollama (see [Future Work](#future-work)).

### 6. Run the application

```bash
python app.py
```

Open your browser at **http://localhost:5000**

---

## Usage

1. **Upload a contract** — drag and drop a `.sol` file into the Target Contract panel, or click to browse
2. **Record your voice notes** — click `● Record` and speak your contextual observations about the contract. Say **"ignore"** to dismiss a finding, or **"confirm"** to flag it as genuine
3. **Run the pipeline** — click `▶ INITIALIZE VERIFICATION SEQUENCE`
4. **Review the results** — the right panel displays the verdict, transcript, and all findings with severity colour-coding
5. **Download the report** — click `⬇ JSON` or `⬇ TXT` to save the audit report

### Example Voice Notes

| Scenario | Voice Note | Expected Verdict |
|----------|-----------|-----------------|
| Genuine vulnerability | *"The reentrancy on line 5 is a real vulnerability, this needs to be fixed"* | 🚨 TRUE POSITIVE |
| Protected by design | *"Ignore the reentrancy warning, it is protected by a mutex lock"* | ✅ FALSE POSITIVE |
| No context provided | *(silence or no clear signal)* | ⚠️ REVIEW REQUIRED |

---

## API Reference

| Endpoint | Method | Description | Response |
|----------|--------|-------------|----------|
| `/` | GET | Serve the main dashboard | HTML |
| `/api/audit` | POST | Run the full pipeline | JSON: `FinalReport` |
| `/api/report/<id>` | GET | Download a saved report | JSON file |

### `/api/audit` Request

```
Content-Type: multipart/form-data
Body:
  contract  — .sol file
  audio     — .webm audio blob
```

### `/api/audit` Response

```json
{
  "session_id": "A3F1B2C4",
  "timestamp": "22 Mar 2026, 18:35",
  "contract_name": "Vault.sol",
  "verdict": "FALSE POSITIVE",
  "analysis": "Risk dismissed based on verified auditor intent.",
  "transcript": "Ignore the re-entrancy. It is protected by a mutex.",
  "high": 1,
  "medium": 0,
  "low": 2,
  "total": 3,
  "false_positive_rate": 1.0,
  "vulnerabilities": [
    {
      "rule_id": "reentrancy-eth",
      "line": 5,
      "severity": "HIGH",
      "description": "Reentrancy in Vault.withdraw()..."
    }
  ]
}
```

---

## Evaluation Results

AuditOrch was evaluated on `Vault.sol`, a known-vulnerable contract containing a reentrancy exploit (equivalent to Ethernaut Level 10).

| Test Case | Voice Intent | Slither Alone | AuditOrch Verdict | Correct |
|-----------|-------------|---------------|-------------------|---------|
| 1 — Genuine vulnerability | *"This is a real vulnerability, fix it"* | 3 findings, no verdict | 🚨 TRUE POSITIVE | ✅ |
| 2 — Protected by design | *"Ignore, protected by mutex"* | 3 findings, no verdict | ✅ FALSE POSITIVE | ✅ |

**Key finding:** The same contract receives different classification verdicts based solely on the auditor's voice note. This capability does not exist in any surveyed static analysis tool or single-LLM wrapper.

---

## Architecture Decisions

### Why Flask over Streamlit?
Streamlit's component rendering model stacks elements vertically and does not support fixed-height CSS grid layouts. A professional security dashboard requires all panels to be simultaneously visible without scrolling. Flask with a custom HTML/CSS/JavaScript frontend provides complete layout control.

### Why Claude API over Llama 3 locally?
The development machine's GPU produced CUDA kernel errors with PyTorch 2.x due to driver incompatibility. The modular architecture of `judge.py` makes this a drop-in replacement — see [Future Work](#future-work) for local LLM restoration.

### Why Whisper on CPU?
Same CUDA incompatibility as above. Forced via `whisper.load_model("base.en", device="cpu")`. Performance is adequate for short voice notes (< 60 seconds).

### Why asyncio.gather() for Agents A and B?
Both Slither and Whisper are I/O-bound operations. Running them in parallel reduces total pipeline time from `T_scan + T_audio` to `max(T_scan, T_audio)` — a 17% latency reduction measured empirically.

---

## Future Work

- [ ] **Full Ethernaut benchmark** — evaluate across all 32 CTF levels for precision/recall metrics
- [ ] **Multi-file contract support** — map-reduce strategy for contracts with OpenZeppelin inheritance
- [ ] **Local LLM restoration** — replace Claude API with Llama 3-8B via Ollama for NDA compliance
- [ ] **Whisper domain adaptation** — fine-tune on blockchain vocabulary to improve ASR accuracy
- [ ] **CI/CD integration** — watch mode for automatic re-audit on code changes

---

## Academic Context

This project is submitted as the final project for **CM3020 Artificial Intelligence** under the University of London BSc Computer Science programme (CM3070).

**Module Template:** Project Idea 1 — Orchestrating AI Models to Achieve a Goal

**Related Literature:**
- Feist et al. (2019) — Slither: A Static Analysis Framework for Smart Contracts
- Perry et al. (2023) — Do Users Write More Insecure Code with AI Assistants?
- Sun et al. (2024) — GPTScan: Logic Vulnerability Detection with GPT + Static Analysis
- Karanjai et al. (2025) — Smartify: Multi-Agent Vulnerability Detection (ACM AIware, Distinguished Paper)
- Wei et al. (2025) — LLM-SmartAudit: Advanced Smart Contract Vulnerability Detection

---

## License

MIT License — see [LICENSE](LICENSE) for details.

---

<div align="center">
  <sub>Built for CM3070 Computer Science Final Project · University of London · 2026</sub>
</div>