"""
Agent B: Intent Recognition Module
Uses OpenAI Whisper to transcribe auditor voice notes.
Captures off-chain ground truth context that static analysis cannot access.
Runs asynchronously in parallel with Agent A.
"""

import asyncio
import logging
import whisper

logger = logging.getLogger("AuditOrch.Listener")


class WhisperListener:
    """
    Asynchronous wrapper for OpenAI Whisper ASR.
    Forces CPU inference for compatibility across environments
    without requiring CUDA-compatible GPU drivers.
    """

    def __init__(self):
        logger.info("Loading Whisper model (base.en) on CPU...")
        self.model = whisper.load_model("base.en", device="cpu")

    async def transcribe_stream(self, audio_path: str) -> str:
        """Entry point. Offloads blocking Whisper inference to a thread executor."""
        logger.info(f"Loading audio buffer from: {audio_path}")
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self._transcribe, audio_path)

    def _transcribe(self, audio_path: str) -> str:
        """
        Runs Whisper transcription on the provided audio file.
        Returns the raw transcript text, or a fallback string on failure.
        """
        try:
            result = self.model.transcribe(audio_path)
            transcript = result["text"].strip()
            logger.info(f"Transcription complete: {transcript}")
            return transcript if transcript else "No intent captured."
        except Exception as e:
            logger.error(f"Whisper transcription failed: {e}")
            return "Transcription failed."