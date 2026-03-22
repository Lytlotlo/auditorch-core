"""
Agent A: Static Analysis Module
Wraps Slither to perform deterministic AST-based vulnerability detection.
Runs asynchronously to avoid blocking the main execution thread.
"""

import asyncio
import logging
import subprocess
import json
from typing import List

from src.models import Vulnerability, Severity

logger = logging.getLogger("AuditOrch.Scanner")


class SlitherScanner:
    """
    Asynchronous wrapper for the Slither static analysis framework.
    Converts raw Slither JSON output into typed Vulnerability objects
    using strict Pydantic validation.
    """

    async def scan_contract(self, file_path: str) -> List[Vulnerability]:
        """Entry point. Offloads blocking Slither subprocess to a thread executor."""
        logger.info(f"Initiating static analysis subprocess for target: {file_path}")
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._run_slither, file_path)

    def _run_slither(self, file_path: str) -> List[Vulnerability]:
        """
        Runs Slither as a subprocess with JSON output mode.
        Parses the structured response and maps it to Vulnerability models.
        """
        try:
            result = subprocess.run(
                ["slither", file_path, "--json", "-"],
                capture_output=True,
                text=True
            )
            # Slither writes JSON to stderr when using --json -
            raw = result.stderr if result.stderr.strip() else result.stdout
            data = json.loads(raw)

            vulnerabilities = []
            for detector in data.get("results", {}).get("detectors", []):
                elements = detector.get("elements", [{}])
                line = 0
                if elements:
                    lines = elements[0].get("source_mapping", {}).get("lines", [0])
                    line = lines[0] if lines else 0

                vuln = Vulnerability(
                    rule_id=detector.get("check", "UNKNOWN"),
                    line=line,
                    severity=self._map_severity(detector.get("impact", "Low")),
                    description=detector.get("description", "No description").strip()
                )
                vulnerabilities.append(vuln)

            logger.info(f"Slither scan complete. Found {len(vulnerabilities)} findings.")
            return vulnerabilities

        except Exception as e:
            logger.error(f"Slither scan failed: {e}")
            return []

    def _map_severity(self, impact: str) -> Severity:
        """Maps Slither impact strings to typed Severity enum values."""
        mapping = {
            "High": Severity.HIGH,
            "Medium": Severity.MEDIUM,
            "Low": Severity.LOW
        }
        return mapping.get(impact, Severity.LOW)