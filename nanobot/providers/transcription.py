"""Voice transcription providers."""

import base64
import os
from pathlib import Path

import httpx
from loguru import logger


class GroqTranscriptionProvider:
    """Voice transcription using Groq's Whisper API."""

    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.environ.get("GROQ_API_KEY")
        self.api_url = "https://api.groq.com/openai/v1/audio/transcriptions"

    async def transcribe(self, file_path: str | Path) -> str:
        if not self.api_key:
            logger.warning("Groq API key not configured for transcription")
            return ""

        path = Path(file_path)
        if not path.exists():
            logger.error("Audio file not found: {}", file_path)
            return ""

        try:
            async with httpx.AsyncClient() as client:
                with open(path, "rb") as f:
                    files = {
                        "file": (path.name, f),
                        "model": (None, "whisper-large-v3"),
                    }
                    headers = {
                        "Authorization": f"Bearer {self.api_key}",
                    }

                    response = await client.post(
                        self.api_url,
                        headers=headers,
                        files=files,
                        timeout=60.0
                    )

                    response.raise_for_status()
                    data = response.json()
                    return data.get("text", "")

        except Exception as e:
            logger.error("Groq transcription error: {}", e)
            return ""


class GatewayTranscriptionProvider:
    """Voice transcription via an OpenAI-compatible chat completions gateway.

    Sends audio as a data-URI inside an image_url content part — the format
    that Gemini's OpenAI-compatible endpoint accepts for inline media.
    """

    MIME_MAP = {
        ".ogg": "audio/ogg",
        ".oga": "audio/ogg",
        ".mp3": "audio/mpeg",
        ".m4a": "audio/mp4",
        ".wav": "audio/wav",
        ".webm": "audio/webm",
        ".flac": "audio/flac",
        ".aac": "audio/aac",
    }

    def __init__(
        self,
        api_key: str,
        api_base: str,
        model: str = "google/gemini-2.5-flash-lite",
    ):
        self.api_key = api_key
        self.api_url = f"{api_base.rstrip('/')}/chat/completions"
        self.model = model

    async def transcribe(self, file_path: str | Path) -> str:
        path = Path(file_path)
        if not path.exists():
            logger.error("Audio file not found: {}", file_path)
            return ""

        audio_b64 = base64.b64encode(path.read_bytes()).decode()
        mime = self.MIME_MAP.get(path.suffix.lower(), "audio/ogg")
        data_uri = f"data:{mime};base64,{audio_b64}"

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {"url": data_uri},
                        },
                        {
                            "type": "text",
                            "text": "Transcribe this audio message exactly. Output only the transcription, nothing else.",
                        },
                    ],
                }
            ],
            "max_tokens": 4096,
        }

        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.api_url,
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                    timeout=60.0,
                )
                if response.status_code >= 400:
                    logger.error("Gateway transcription HTTP {}: {}", response.status_code, response.text[:500])
                    return ""
                data = response.json()
                text = data["choices"][0]["message"]["content"].strip()
                return text

        except Exception as e:
            logger.error("Gateway transcription error: {}", e)
            return ""
