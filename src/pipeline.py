"""
Pipeline Orchestrator
Coordinates the three agents using asyncio parallel execution.
Separates orchestration logic from UI concerns entirely.
"""

import asyncio
import logging
import uuid
from datetime import datetime
from typing import Tuple, List

from src.agents.scanner import SlitherScanner
from src.agents.listener import WhisperListener
from src.agents.judge import LlamaJudge
from src.models import Vulnerability, FinalReport

logger = logging.getLogger("AuditOrch.Pipeline")


class AuditPipeline:
    """
    Hub-and-spoke orchestrator.
    Spawns Agent A and Agent B in parallel using asyncio.gather(),
    then passes their outputs to Agent C for synthesis.

    Performance: T_total = max(T_scan, T_audio) rather than T_scan + T_audio.
    This is a measurable reduction in latency for real-world audit sessions.
    """

    def __init__(self):
        self.scanner = SlitherScanner()
        self.listener = WhisperListener()
        self.judge = LlamaJudge()

    async def _run_agents(
        self,
        contract_path: str,
        audio_path: str
    ) -> Tuple[List[Vulnerability], str]:
        """Runs Agent A and Agent B concurrently."""
        logger.info("Spawning Agent A (Scanner) and Agent B (Listener) in parallel...")
        scan_task = asyncio.create_task(self.scanner.scan_contract(contract_path))
        audio_task = asyncio.create_task(self.listener.transcribe_stream(audio_path))
        vulnerabilities, transcript = await asyncio.gather(scan_task, audio_task)
        return vulnerabilities, transcript

    def run(self, contract_path: str, audio_path: str) -> FinalReport:
        """
        Synchronous entry point for the full pipeline.
        Runs the async agents and passes results to the Judge.

        Returns:
            FinalReport: Fully validated Pydantic report object
        """
        logger.info("=== AuditOrch Pipeline v1.0 Starting ===")

        vulnerabilities, transcript = asyncio.run(
            self._run_agents(contract_path, audio_path)
        )

        logger.info("Aggregating multimodal inputs for Agent C...")
        verdict, analysis, fpr = self.judge.reason(vulnerabilities, transcript)

        report = FinalReport(
            audit_id=str(uuid.uuid4())[:8].upper(),
            timestamp=datetime.now(),
            detected_vulnerabilities=vulnerabilities,
            ai_analysis=analysis,
            false_positive_rate=fpr
        )

        logger.info(f"Pipeline complete. Verdict: {verdict}")
        return report, verdict, transcript