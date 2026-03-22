"""
Storage Module
Handles persistence of audit history to disk using pickle serialisation.
Isolated from UI and pipeline logic following the Single Responsibility Principle.
"""

import os
import pickle
import logging
from typing import List, Dict

logger = logging.getLogger("AuditOrch.Storage")

HISTORY_FILE = "audit_history.pkl"


def load_history() -> List[Dict]:
    """Loads audit history from disk. Returns empty list if no history exists."""
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "rb") as f:
                return pickle.load(f)
        except Exception as e:
            logger.error(f"Failed to load history: {e}")
            return []
    return []


def save_history(history: List[Dict]) -> None:
    """Persists audit history to disk."""
    try:
        with open(HISTORY_FILE, "wb") as f:
            pickle.dump(history, f)
    except Exception as e:
        logger.error(f"Failed to save history: {e}")


def build_history_entry(
    session_id: str,
    timestamp: str,
    contract_name: str,
    verdict: str,
    findings_count: int,
    report_json: dict
) -> Dict:
    """Constructs a standardised history entry dict."""
    return {
        "session_id": session_id,
        "timestamp": timestamp,
        "contract_name": contract_name,
        "verdict": verdict,
        "findings_count": findings_count,
        "report_json": report_json
    }