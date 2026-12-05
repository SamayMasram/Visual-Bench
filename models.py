"""Vision model adapters: Ollama native API and OpenAI-compatible APIs."""
from __future__ import annotations
import base64, json, os, re, time
from pathlib import Path
from typing import Any
import requests

SYSTEM_PROMPT = ("You are being evaluated on visual understanding. Answer only the question using the image. "
                "Return a single JSON object with one key, answer. Do not explain. Example: {\"answer\": 3}")

def _parse_answer(text: str) -> Any:
    text = text.strip()
    try:
        obj = json.loads(text)
        if isinstance(obj, dict) and "answer" in obj: return obj["answer"]
        return obj
    except Exception:
        match = re.search(r'\{.*?"answer"\s*:\s*(.*?)[}\n]', text, re.S)
        if match:
            raw = match.group(1).strip().rstrip(",")
            try: return json.loads(raw)
            except Exception: return raw.strip('"\' ')
        return text

class OllamaVision:
    def __init__(self, model: str | None = None, base_url: str | None = None, timeout: int = 180):
        self.model = model or os.getenv("OLLAMA_VISION_MODEL", "llava:7b")
        self.base_url = (base_url or os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")).rstrip("/")
        self.timeout = timeout
        self.name = f"ollama:{self.model}"
        self._image_cache: dict[str, str] = {}

    def _encode_image(self, image_path: str) -> str:
        if image_path not in self._image_cache:
            self._image_cache[image_path] = base64.b64encode(
                Path(image_path).read_bytes()
            ).decode("ascii")
        return self._image_cache[image_path]

    def predict(self, image_path: str, question: str) -> dict:
        encoded = self._encode_image(image_path)
        started = time.perf_counter()
        try:
            r = requests.post(self.base_url + "/api/chat", json={
                "model": self.model,
                "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                             {"role": "user", "content": question, "images": [encoded]}],
                "stream": False, "format": "json", "options": {"temperature": 0}
            }, timeout=self.timeout)
            r.raise_for_status()
            body = r.json()
            raw = body.get("message", {}).get("content", "")
            return {"model": self.name, "prediction": _parse_answer(raw),
                    "raw_response": raw, "latency_ms": round((time.perf_counter()-started)*1000), "status": "success"}
        except Exception as exc:
            return {"model": self.name, "prediction": None, "raw_response": "",
                    "latency_ms": round((time.perf_counter()-started)*1000), "status": "error", "error": str(exc)}

class OpenAICompatibleVision:
    """Works with OpenAI and compatible endpoints that accept image_url data URLs."""
    def __init__(self, model: str | None = None, api_key: str | None = None,
                 base_url: str | None = None, name: str | None = None, timeout: int = 180):
        self.model = model or os.getenv("VISION_API_MODEL", "gpt-4o-mini")
        self.api_key = api_key or os.getenv("VISION_API_KEY") or os.getenv("OPENAI_API_KEY")
        self.base_url = (base_url or os.getenv("VISION_API_BASE_URL", "https://api.openai.com/v1")).rstrip("/")
        self.name = name or os.getenv("VISION_API_NAME", self.model)
        self.timeout = timeout
        self._image_cache: dict[str, str] = {}
        if not self.api_key: raise ValueError("Set VISION_API_KEY (or OPENAI_API_KEY) in environment/.env")

    def _encode_image(self, image_path: str) -> str:
        if image_path not in self._image_cache:
            self._image_cache[image_path] = base64.b64encode(
                Path(image_path).read_bytes()
            ).decode("ascii")
        return self._image_cache[image_path]

    def predict(self, image_path: str, question: str) -> dict:
        suffix = Path(image_path).suffix.lower()
        mime = "image/jpeg" if suffix in (".jpg", ".jpeg") else "image/png"
        encoded = self._encode_image(image_path)
        started = time.perf_counter()
        try:
            r = requests.post(self.base_url + "/chat/completions", headers={"Authorization": f"Bearer {self.api_key}"}, json={
                "model": self.model, "temperature": 0,
                "messages": [{"role": "system", "content": SYSTEM_PROMPT},
                             {"role": "user", "content": [
                                 {"type": "text", "text": question},
                                 {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{encoded}"}}
                             ]}]
            }, timeout=self.timeout)
            r.raise_for_status()
            raw = r.json()["choices"][0]["message"]["content"]
            if isinstance(raw, list): raw = " ".join(x.get("text", "") for x in raw if isinstance(x, dict))
            return {"model": self.name, "prediction": _parse_answer(raw), "raw_response": raw,
                    "latency_ms": round((time.perf_counter()-started)*1000), "status": "success"}
        except Exception as exc:
            return {"model": self.name, "prediction": None, "raw_response": "",
                    "latency_ms": round((time.perf_counter()-started)*1000), "status": "error", "error": str(exc)}

def configured_models():
    """Return configured providers; missing API credentials do not block local evaluation."""
    result = []
    if os.getenv("OLLAMA_VISION_MODEL"):
        result.append(OllamaVision())
    if os.getenv("VISION_API_KEY") or os.getenv("OPENAI_API_KEY"):
        result.append(OpenAICompatibleVision())
    return result
