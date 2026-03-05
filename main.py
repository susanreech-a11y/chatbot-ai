"""
FastAPI AI Chatbot Backend with OpenAI Voice API
RESTful backend for AI chatbot with text and voice I/O
Designed to work with ESP32 and other IoT devices
"""

import os
import logging
import sys
from pathlib import Path
from typing import Optional
import io
import base64

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
import openai

# ── Configuration ────────────────────────────────────────────────────────────
load_dotenv()
openai.api_key = os.getenv("OPENAI_API_KEY")
MODEL = "gpt-3.5-turbo"
SYSTEM_PROMPT = "You are a helpful assistant."
MAX_MESSAGES = 20  # Rolling context window
API_TIMEOUT = 30.0
AUDIO_DIR = Path(__file__).parent / "audio_cache"
AUDIO_DIR.mkdir(exist_ok=True)

# ── Logging Configuration ────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("chatbot.log"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# ── FastAPI App Setup ────────────────────────────────────────────────────────
app = FastAPI(
    title="AI Chatbot API",
    description="RESTful API for AI chatbot with voice capabilities",
    version="1.0.0"
)

# Enable CORS for ESP32 and other devices
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Global State ─────────────────────────────────────────────────────────────
messages: list[dict] = [{"role": "system", "content": SYSTEM_PROMPT}]


# ── Pydantic Models ──────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = 500


class ChatResponse(BaseModel):
    response: str


class SpeakRequest(BaseModel):
    text: str
    voice: Optional[str] = "alloy"  # Options: alloy, echo, fable, onyx, nova, shimmer


class HealthResponse(BaseModel):
    status: str
    api_key_configured: bool


# ── Helper Functions ─────────────────────────────────────────────────────────

def update_messages(role: str, content: str):
    """Add a message to the history and trim if necessary."""
    global messages
    messages.append({"role": role, "content": content})
    if len(messages) > MAX_MESSAGES:
        messages = [messages[0]] + messages[-(MAX_MESSAGES - 1):]
    logger.debug(f"Message added (role={role}); total={len(messages)}")


def call_openai(messages_list, temperature: float = 0.7, max_tokens: int = 500):
    """Internal helper to call ChatCompletion with error handling."""
    try:
        return openai.ChatCompletion.create(
            model=MODEL,
            messages=messages_list,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=API_TIMEOUT
        )
    except openai.error.RateLimitError:
        raise HTTPException(status_code=429, detail="OpenAI rate limit exceeded")
    except openai.error.APIConnectionError:
        raise HTTPException(status_code=503, detail="OpenAI connection error")
    except openai.error.AuthenticationError:
        raise HTTPException(status_code=401, detail="Invalid OpenAI API key")
    except openai.error.APIError as e:
        logger.error(f"OpenAI API error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


def generate_speech(text: str, voice: str = "alloy") -> bytes:
    """Return MP3 audio bytes for given text. Tries offline TTS before falling back."""
    if voice not in ["alloy", "echo", "fable", "onyx", "nova", "shimmer"]:
        raise ValueError(f"Invalid voice: {voice}")

    try:
        import pyttsx3
        engine = pyttsx3.init()
        out_path = AUDIO_DIR / "ttsaudio.mp3"
        engine.save_to_file(text, str(out_path))
        engine.runAndWait()
        with open(out_path, "rb") as f:
            return f.read()
    except Exception:
        # fallback to gTTS for network-based TTS
        from gtts import gTTS
        buf = io.BytesIO()
        tts = gTTS(text)
        tts.write_to_fp(buf)
        return buf.getvalue()


# ── API Endpoints ───────────────────────────────────────────────────────────

@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse(status="healthy", api_key_configured=bool(openai.api_key))


@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    if not request.message or not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    update_messages("user", request.message)
    resp = call_openai(messages, temperature=request.temperature, max_tokens=request.max_tokens)
    ai_text = resp.choices[0].message["content"]
    update_messages("assistant", ai_text)
    return ChatResponse(response=ai_text)


@app.post("/api/speak")
async def speak_endpoint(request: SpeakRequest):
    if not request.text or not request.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty")
    try:
        audio_bytes = generate_speech(request.text, request.voice)
        return FileResponse(io.BytesIO(audio_bytes), media_type="audio/mpeg", filename="response.mp3")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/chat-with-voice")
async def chat_with_voice(request: ChatRequest, voice: Optional[str] = "alloy"):
    if not request.message or not request.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    update_messages("user", request.message)
    resp = call_openai(messages, temperature=request.temperature, max_tokens=request.max_tokens)
    ai_text = resp.choices[0].message["content"]
    update_messages("assistant", ai_text)
    audio_bytes = generate_speech(ai_text, voice)
    audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")
    return JSONResponse({"response": ai_text, "audio": audio_b64, "audio_format": "mp3", "voice": voice})


@app.post("/api/reset")
async def reset_conversation():
    global messages
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    return JSONResponse({"status": "reset"})


@app.get("/api/system-prompt")
async def get_system_prompt():
    return JSONResponse({"system_prompt": SYSTEM_PROMPT})


@app.post("/api/system-prompt")
async def set_system_prompt(prompt: str):
    global messages, SYSTEM_PROMPT
    if not prompt or not prompt.strip():
        raise HTTPException(status_code=400, detail="Prompt cannot be empty")
    SYSTEM_PROMPT = prompt.strip()
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    return JSONResponse({"status": "success", "system_prompt": SYSTEM_PROMPT})


# ── Root endpoint ────────────────────────────────────────────────────────────

@app.get("/")
async def root():
    return JSONResponse({
        "name": "AI Chatbot API",
        "version": "1.0.0",
        "description": "RESTful API for AI chatbot with text and voice I/O",
        "docs": "/docs",
        "redoc": "/redoc",
        "endpoints": {
            "POST /api/chat": "Send text message and get AI response",
            "POST /api/speak": "Convert text to speech (returns MP3 file)",
            "POST /api/chat-with-voice": "Chat + voice in one request (returns JSON with base64 audio)",
            "GET /api/health": "Check API health status",
            "POST /api/reset": "Reset conversation history",
            "GET /api/system-prompt": "Get current system prompt",
            "POST /api/system-prompt": "Set a new system prompt"
        }
    })


# ── Main Entry Point ───────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn

    logger.info("Starting FastAPI AI Chatbot Backend")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
