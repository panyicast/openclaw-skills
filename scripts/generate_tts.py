#!/usr/bin/env python3
"""
Generate TTS audio via Qwen TTS Realtime API.
Usage: python generate_tts.py "text to speak"
Output: base64-encoded WAV on stdout
"""
import sys
import os
import base64
import struct
import threading
from pathlib import Path

import dashscope
from dashscope.audio.qwen_tts_realtime import QwenTtsRealtime, QwenTtsRealtimeCallback, AudioFormat

VOICE = "qwen-tts-vc-yanziniang-voice-20260322115028997-93a2"
MODEL = "qwen3-tts-vc-realtime-2026-01-15"
WS_URL = "wss://dashscope.aliyuncs.com/api-ws/v1/realtime"


def load_api_key() -> str:
    key = os.getenv("DASHSCOPE_API_KEY")
    if key:
        return key
    env_file = Path(__file__).resolve().parents[3] / "workspace" / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("DASHSCOPE_API_KEY="):
                return line.split("=", 1)[1].strip().strip("\"'")
    return ""


def pcm_to_wav(pcm: bytes, rate: int = 24000, channels: int = 1, width: int = 2) -> bytes:
    data_len = len(pcm)
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF", 36 + data_len, b"WAVE",
        b"fmt ", 16, 1, channels, rate,
        rate * channels * width, channels * width, width * 8,
        b"data", data_len,
    )
    return header + pcm


class Collector(QwenTtsRealtimeCallback):
    def __init__(self):
        self.chunks: list[bytes] = []
        self._done = threading.Event()

    def on_open(self): pass
    def on_close(self, code, msg): pass

    def on_event(self, response: dict):
        t = response.get("type", "")
        if t == "response.audio.delta":
            self.chunks.append(base64.b64decode(response["delta"]))
        elif t == "session.finished":
            self._done.set()

    def wait(self, timeout: int = 30):
        self._done.wait(timeout=timeout)


def main():
    if len(sys.argv) < 2:
        print("Usage: generate_tts.py <text>", file=sys.stderr)
        sys.exit(1)

    text = " ".join(sys.argv[1:])

    api_key = load_api_key()
    if not api_key:
        print("DASHSCOPE_API_KEY not found", file=sys.stderr)
        sys.exit(1)

    dashscope.api_key = api_key

    cb = Collector()
    client = QwenTtsRealtime(model=MODEL, callback=cb, url=WS_URL)
    client.connect()
    client.update_session(
        voice=VOICE,
        response_format=AudioFormat.PCM_24000HZ_MONO_16BIT,
        mode="server_commit",
    )
    client.append_text(text)
    client.finish()
    cb.wait()

    wav = pcm_to_wav(b"".join(cb.chunks))
    print(base64.b64encode(wav).decode())


if __name__ == "__main__":
    main()
