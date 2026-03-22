"""
AuditOrch — Flask Server
CM3020 Artificial Intelligence Final Project
Student: 220312949
"""

import os
import json
import pickle
import logging
from datetime import datetime
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
from src.pipeline import AuditPipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)-20s | %(levelname)-8s | %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger("AuditOrch.Server")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

UPLOAD_FOLDER = "uploads"
NOTES_FOLDER = "notes"
HISTORY_FILE = "audit_history.pkl"
REPORTS_FOLDER = "reports"

for folder in [UPLOAD_FOLDER, NOTES_FOLDER, REPORTS_FOLDER]:
    os.makedirs(folder, exist_ok=True)


def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "rb") as f:
                return pickle.load(f)
        except Exception:
            return []
    return []


def save_history(history):
    with open(HISTORY_FILE, "wb") as f:
        pickle.dump(history, f)


@app.route("/")
def index():
    return render_template("index.html", history=load_history())


@app.route("/api/audit", methods=["POST"])
def run_audit():
    if "contract" not in request.files or "audio" not in request.files:
        return jsonify({"error": "Missing contract or audio file"}), 400

    contract_file = request.files["contract"]
    audio_file = request.files["audio"]

    contract_filename = secure_filename(contract_file.filename)
    audio_filename = secure_filename(audio_file.filename or "recording.mp3")

    contract_path = os.path.join(UPLOAD_FOLDER, contract_filename)
    audio_path = os.path.join(NOTES_FOLDER, audio_filename)

    contract_file.save(contract_path)
    audio_file.save(audio_path)

    logger.info(f"Running audit: {contract_filename}")

    try:
        pipeline = AuditPipeline()
        report, verdict, transcript = pipeline.run(contract_path, audio_path)

        with open(contract_path, "r") as f:
            contract_content = f.read()

        vulns = report.detected_vulnerabilities
        high = sum(1 for v in vulns if v.severity == "HIGH")
        medium = sum(1 for v in vulns if v.severity == "MEDIUM")
        low = sum(1 for v in vulns if v.severity == "LOW")
        timestamp = datetime.now().strftime("%d %b %Y, %H:%M")

        result = {
            "session_id": report.audit_id,
            "timestamp": timestamp,
            "contract_name": contract_filename,
            "contract_content": contract_content,
            "verdict": verdict,
            "analysis": report.ai_analysis,
            "transcript": transcript,
            "high": high, "medium": medium, "low": low,
            "total": len(vulns),
            "false_positive_rate": report.false_positive_rate,
            "vulnerabilities": [
                {"rule_id": v.rule_id, "line": v.line,
                 "severity": v.severity, "description": v.description}
                for v in vulns
            ]
        }

        report_path = os.path.join(REPORTS_FOLDER, f"audit_{report.audit_id}.json")
        with open(report_path, "w") as f:
            json.dump(result, f, indent=2, default=str)

        history = load_history()
        history.append({
            "session_id": report.audit_id,
            "timestamp": timestamp,
            "contract_name": contract_filename,
            "verdict": verdict,
            "findings_count": len(vulns),
            "high": high,
            "report_path": report_path
        })
        save_history(history)

        return jsonify(result)

    except Exception as e:
        logger.error(f"Pipeline failed: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/history")
def get_history():
    return jsonify(load_history())


@app.route("/api/report/<session_id>")
def download_report(session_id):
    path = os.path.join(REPORTS_FOLDER, f"audit_{session_id}.json")
    if os.path.exists(path):
        return send_file(path, as_attachment=True)
    return jsonify({"error": "Not found"}), 404


if __name__ == "__main__":
    logger.info("Starting AuditOrch on http://localhost:5000")
    app.run(debug=True, port=5000, threaded=True)