# backend/app/routers/voice.py
"""
Voice transcription endpoints using whisper.cpp (preferred) with Vosk fallback.
Endpoint:
  POST /voice/transcribe
Request:
  multipart/form-data with field "file" (audio file), optional "user_id"
Response:
  {
    "transcript": "text",
    "language": "hi" | "en" | null,
    "duration": 3.24,
    "confidence": 0.87,
    "alternatives": [{"text": "...", "confidence": 0.7}, ...]
  }
"""

import os
import shutil
import subprocess
import uuid
import logging
from fastapi import APIRouter, File, UploadFile, Form, HTTPException
from ..config import settings
from ..utils.retries import retry_async
import aiofiles
import json
import wave
import contextlib
from pathlib import Path

logger = logging.getLogger("kisansahayak.voice")
router = APIRouter(prefix="/voice", tags=["voice"])

# Config: path to whisper.cpp executable & model
WHISPER_CPP_BIN = os.getenv("WHISPER_CPP_BIN", settings.WHISPER_CPP_PATH or "/usr/local/bin/whisper.cpp")
WHISPER_MODEL_DIR = os.getenv("WHISPER_MODEL_DIR", "/models/whisper")  # directory with ggml model file
WHISPER_MODEL_FILE = os.getenv("WHISPER_MODEL_FILE", "ggml-medium.bin")  # example

# Vosk fallback config
USE_VOSK_FALLBACK = os.getenv("USE_VOSK_FALLBACK", "true").lower() in ("1", "true", "yes")
VOSK_MODEL_PATH = os.getenv("VOSK_MODEL_PATH", settings.VOSK_MODEL_PATH or "/models/vosk")

async def save_upload_to_tmp(upload_file: UploadFile, dest_dir: str = "/tmp"):
    """Save UploadFile to a unique temp path and return path."""
    ext = Path(upload_file.filename).suffix or ".wav"
    tmp_path = Path(dest_dir) / f"{uuid.uuid4().hex}{ext}"
    async with aiofiles.open(tmp_path, "wb") as out:
        content = await upload_file.read()
        await out.write(content)
    return str(tmp_path)

def get_audio_duration(path: str) -> float:
    """Return duration of WAV/PCM file in seconds when possible."""
    try:
        with contextlib.closing(wave.open(path,'r')) as f:
            frames = f.getnframes()
            rate = f.getframerate()
            return frames / float(rate)
    except Exception:
        return 0.0

def run_whisper_cpp(audio_path: str, model_dir: str = WHISPER_MODEL_DIR, model_file: str = WHISPER_MODEL_FILE):
    """
    Run whisper.cpp binary with given audio. Assumes whisper.cpp binary accepts args:
      --model <model-file> --file <audio> --language <auto|xx> --output-vtt <optional>
    NOTE: Adjust arguments to match the version you use.
    """
    model_path = str(Path(model_dir) / model_file)
    if not Path(model_path).exists():
        raise FileNotFoundError(f"Whisper model file not found at {model_path}")
    # Example invocation: whisper.cpp -m <model> -f <audio> --task transcribe --output-format json
    cmd = [
        WHISPER_CPP_BIN,
        "-m", model_path,
        "-f", audio_path,
        "--task", "transcribe",
        "--output-format", "json"
    ]
    logger.info("Running whisper.cpp: %s", " ".join(cmd))
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        raise RuntimeError(f"whisper.cpp failed: {proc.stderr[:400]}")
    # Expected: JSON string in stdout
    try:
        out = proc.stdout.strip()
        # Some builds print extra logs; try to find first "{" and parse
        j = json.loads(out[out.find("{"):])
        # j expected keys: segments, text, language (varies by build)
        return j
    except Exception as e:
        logger.exception("Failed to parse whisper.cpp output: %s", e)
        raise

def run_vosk_transcribe(audio_path: str):
    """Simple Vosk transcription fallback (requires vosk & model installed)."""
    try:
        from vosk import Model, KaldiRecognizer
        import json
        wf = wave.open(audio_path, "rb")
        model = Model(VOSK_MODEL_PATH)
        rec = KaldiRecognizer(model, wf.getframerate())
        rec.SetWords(True)
        results = []
        while True:
            data = wf.readframes(4000)
            if len(data) == 0:
                break
            if rec.AcceptWaveform(data):
                results.append(json.loads(rec.Result()))
        results.append(json.loads(rec.FinalResult()))
        # concatenate transcripts
        text = " ".join([r.get("text","") for r in results])
        # Construct simple response similar to whisper
        return {"text": text, "segments": [], "language": None}
    except Exception as e:
        logger.exception("Vosk failed: %s", e)
        raise

@router.post("/transcribe")
async def transcribe(file: UploadFile = File(...), user_id: str = Form(None)):
    """
    Endpoint for clients to send recorded audio.
    Returns transcript + metadata for confirmation in frontend.
    """
    # 1) Save uploaded file
    try:
        tmp_path = await save_upload_to_tmp(file)
    except Exception as e:
        logger.exception("Failed saving upload: %s", e)
        raise HTTPException(status_code=500, detail="Failed to save uploaded audio")

    # 2) Convert to WAV if needed (whisper.cpp often supports many formats but ensure WAV)
    # Use ffmpeg if available
    wav_path = tmp_path
    try:
        ext = Path(tmp_path).suffix.lower()
        if ext not in [".wav", ".pcm"]:
            # convert using ffmpeg if present
            conv_path = str(Path("/tmp") / f"{uuid.uuid4().hex}.wav")
            cmd = ["ffmpeg", "-y", "-i", tmp_path, "-ar", "16000", "-ac", "1", conv_path]
            subprocess.run(cmd, capture_output=True, check=True, timeout=30)
            wav_path = conv_path
            # optionally remove original
    except Exception as e:
        logger.warning("ffmpeg conversion failed or not present: %s", e)
        # continue with original path (may still work)

    # 3) Try whisper.cpp with retry
    try:
        result_json = await retry_async(lambda: run_whisper_cpp(wav_path), retries=2, initial_delay=1)
        # parse result
        transcript = result_json.get("text") or ""
        segments = result_json.get("segments", [])
        confidence = None
        if segments:
            # average word confidence if available
            confidences = [s.get("avg_logprob") for s in segments if s.get("avg_logprob") is not None]
            # convert avg_logprob to a simplistic confidence estimate (not exact)
            if confidences:
                import math
                avg_log = sum(confidences) / len(confidences)
                confidence = float(1/(1+math.exp(-avg_log)))  # rough sigmoid mapping
        response = {
            "transcript": transcript.strip(),
            "language": result_json.get("language"),
            "duration": get_audio_duration(wav_path),
            "confidence": confidence,
            "alternatives": [],  # whisper.cpp build may include n-best; map here if present
        }
        # Optionally store transcription event in DB (not shown)
        return response
    except Exception as e:
        logger.exception("whisper.cpp failed, attempting Vosk fallback: %s", e)
        if USE_VOSK_FALLBACK:
            try:
                vosk_result = run_vosk_transcribe(wav_path)
                return {"transcript": vosk_result.get("text","").strip(), "language": None, "duration": get_audio_duration(wav_path), "confidence": None, "alternatives": []}
            except Exception as e2:
                logger.exception("Vosk fallback failed: %s", e2)
                raise HTTPException(status_code=500, detail="Transcription failed")
        else:
            raise HTTPException(status_code=500, detail="Transcription failed")

