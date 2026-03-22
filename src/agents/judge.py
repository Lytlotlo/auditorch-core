"""
Agent C: Synthesis and Reasoning Module
Uses Claude API for Chain-of-Thought reasoning.
Classifies findings as TRUE or FALSE POSITIVE based on
static analysis output and auditor voice intent.
"""

import logging
import requests
from typing import List, Tuple
from src.models import Vulnerability

logger = logging.getLogger("AuditOrch.Judge")

CLAUDE_API_URL = "https://api.anthropic.com/v1/messages"
MODEL = "claude-sonnet-4-20250514"


class LlamaJudge:

    def reason(
        self,
        vulnerabilities: List[Vulnerability],
        transcript: str
    ) -> Tuple[str, str, float]:

        logger.info("Executing Claude Chain-of-Thought reasoning...")

        if not vulnerabilities:
            return "NO FINDINGS", "No vulnerabilities detected by static analysis.", 0.0

        findings_text = "\n".join([
            f"- [{v.severity}] {v.rule_id} on line {v.line}: {v.description[:150]}"
            for v in vulnerabilities
        ])

        prompt = f"""You are a senior smart contract security auditor.

You have received the following static analysis findings:
{findings_text}

The human auditor has provided these verbal notes:
"{transcript}"

Your task:
1. Analyse whether the auditor's intent supports or dismisses the findings
2. Determine if the HIGH severity findings are TRUE POSITIVES or FALSE POSITIVES
3. Provide a clear, concise verdict

Respond in this exact format:
VERDICT: [TRUE POSITIVE or FALSE POSITIVE or REVIEW REQUIRED]
REASONING: [2-3 sentences explaining your decision]
CONFIDENCE: [HIGH or MEDIUM or LOW]"""

        try:
            response = requests.post(
                CLAUDE_API_URL,
                headers={
                    "Content-Type": "application/json",
                    "anthropic-version": "2023-06-01"
                },
                json={
                    "model": MODEL,
                    "max_tokens": 300,
                    "messages": [{"role": "user", "content": prompt}]
                },
                timeout=30
            )

            if response.status_code == 200:
                data = response.json()
                text = data["content"][0]["text"].strip()
                logger.info(f"Claude response: {text}")

                verdict = "REVIEW REQUIRED"
                reasoning = text
                fpr = 0.5

                for line in text.split("\n"):
                    if line.startswith("VERDICT:"):
                        v = line.replace("VERDICT:", "").strip()
                        if "FALSE POSITIVE" in v:
                            verdict = "FALSE POSITIVE"
                            fpr = 1.0
                        elif "TRUE POSITIVE" in v:
                            verdict = "TRUE POSITIVE"
                            fpr = 0.0
                    if line.startswith("REASONING:"):
                        reasoning = line.replace("REASONING:", "").strip()

                return verdict, reasoning, fpr
            else:
                logger.error(f"Claude API error: {response.status_code}")
                return self._fallback(vulnerabilities, transcript)

        except Exception as e:
            logger.error(f"Claude API failed: {e}")
            return self._fallback(vulnerabilities, transcript)

    def _fallback(self, vulnerabilities, transcript):
        """Keyword fallback if API is unavailable."""
        transcript_lower = transcript.lower()
        dismiss = ["ignore", "dismiss", "false", "safe", "intentional", "protected", "mutex", "honeypot"]
        confirm = ["confirm", "dangerous", "vulnerable", "exploit", "attack", "critical", "fix"]

        if any(kw in transcript_lower for kw in dismiss):
            return "FALSE POSITIVE", "Risk dismissed based on auditor intent.", 1.0
        elif any(kw in transcript_lower for kw in confirm):
            return "TRUE POSITIVE", "Vulnerability confirmed by auditor.", 0.0
        else:
            high = sum(1 for v in vulnerabilities if v.severity == "HIGH")
            if high > 0:
                return "TRUE POSITIVE", f"{high} HIGH severity finding(s) require manual review.", 0.0
            return "REVIEW REQUIRED", "Manual review recommended.", 0.5