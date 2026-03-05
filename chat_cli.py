"""
Enhanced Terminal Chatbot with Voice I/O and ESP32 Integration
Supports microphone input, voice output, and ESP32 device communication
"""

from dotenv import load_dotenv
import os
import sys
import logging
import openai
import speech_recognition as sr
import pyttsx3
import warnings
import requests
import base64
import io
import ctypes
from ctypes.util import find_library

# ─── ALSA Error Suppression ────────────────────────────────────────────────
# Suppress ALSA library warnings about missing PCM configurations
try:
    ERROR_HANDLER_FUNC = ctypes.CFUNCTYPE(ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, 
                                          ctypes.c_int, ctypes.c_char_p, ctypes.c_char_p)
    def py_error_handler(filename, line, function, err, fmt):
        return 0
    c_error_handler = ERROR_HANDLER_FUNC(py_error_handler)
    asound = ctypes.cdll.LoadLibrary(find_library('asound'))
    asound.snd_lib_error_set_handler(c_error_handler)
except (OSError, AttributeError, TypeError):
    pass

warnings.filterwarnings("ignore", category=DeprecationWarning)

# ─── Configuration ────────────────────────────────────────────────────────
load_dotenv()
openai.api_key = os.getenv("OPENAI_API_KEY")

# ESP32 Server configuration
ESP32_SERVER_URL = os.getenv("ESP32_SERVER_URL", "http://localhost:5000")
USE_ESP32 = os.getenv("USE_ESP32", "false").lower() == "true"

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize speech engines once
recognizer = sr.Recognizer()
recognizer.dynamic_energy_threshold = True
engine = pyttsx3.init()
engine.setProperty('rate', 150)


# ─── Microphone Input ──────────────────────────────────────────────────────
def get_voice_input_local(device_index=0):
    """Record from microphone and transcribe via Google STT.
    
    Args:
        device_index: microphone device index (default: 0 for first mic)
    
    Returns:
        Recognized text, or empty string on error
    """
    try:
        with sr.Microphone(device_index=device_index) as source:
            print("\n🎤 Listening... speak clearly into your microphone.")
            print("   (Adjusting for ambient noise...)")
            
            recognizer.adjust_for_ambient_noise(source, duration=1.0)
            recognizer.energy_threshold = 4000
            
            print("   Ready! Speak now...\n")
            audio = recognizer.listen(source, timeout=10, phrase_time_limit=15)
        
        print("   Processing audio...\n")
        text = recognizer.recognize_google(audio)
        print(f"✓ You said: {text}\n")
        return text
    
    except sr.UnknownValueError:
        print("❌ Could not understand your speech. Please speak more clearly and try again.\n")
        return ""
    
    except sr.RequestError as e:
        print(f"❌ Speech recognition service error: {e}\n")
        return ""
    
    except sr.WaitTimeoutError:
        print("❌ No speech detected. Make sure your microphone is not muted and speak louder.\n")
        return ""
    
    except Exception as e:
        print(f"❌ Microphone error: {e}\n")
        return ""


# ─── ESP32 Voice Input ─────────────────────────────────────────────────────
def get_voice_input_esp32():
    """Receive voice input from ESP32 device via HTTP endpoint.
    
    Returns:
        Recognized text, or empty string on error
    """
    try:
        print("\n📱 Waiting for voice input from ESP32 device...")
        print(f"   (Server: {ESP32_SERVER_URL})\n")
        
        # In production, this would be a streaming endpoint or webhook
        # For now, we'll provide a manual input option
        response = requests.get(f"{ESP32_SERVER_URL}/get-audio-input", timeout=30)
        
        if response.status_code == 200:
            data = response.json()
            text = data.get('text', '')
            if text:
                print(f"✓ ESP32 received: {text}\n")
                return text
            else:
                print("❌ No speech detected from ESP32 device.\n")
                return ""
        else:
            print(f"❌ ESP32 server error: {response.status_code}\n")
            return ""
    
    except requests.exceptions.ConnectionError:
        print(f"❌ Cannot connect to ESP32 server at {ESP32_SERVER_URL}\n")
        print("   Make sure the local server is running:\n")
        print("   $ cd local_server && python app.py\n")
        return ""
    
    except Exception as e:
        print(f"❌ ESP32 communication error: {e}\n")
        return ""


# ─── Voice Output ──────────────────────────────────────────────────────────
def speak(text: str, device: str = "local"):
    """Speak out text and optionally send to ESP32.
    
    Args:
        text: Text to speak
        device: 'local' for speaker, 'esp32' for ESP32, or 'both'
    """
    try:
        if device in ["local", "both"]:
            print(f"\n🔊 Speaking response...\n")
            engine.say(text)
            engine.runAndWait()
        
        if device in ["esp32", "both"] and USE_ESP32:
            try:
                # Generate speech and send to ESP32
                from gtts import gTTS
                buf = io.BytesIO()
                tts = gTTS(text, lang='en')
                tts.write_to_fp(buf)
                audio_bytes = buf.getvalue()
                audio_b64 = base64.b64encode(audio_bytes).decode('utf-8')
                
                response = requests.post(
                    f"{ESP32_SERVER_URL}/play-audio",
                    json={"audio": audio_b64},
                    timeout=10
                )
                
                if response.status_code != 200:
                    logger.warning(f"ESP32 audio playback error: {response.status_code}")
            
            except Exception as e:
                logger.warning(f"ESP32 audio playback failed: {e}")
    
    except Exception as e:
        logger.warning(f"Text-to-speech error: {e}")
        print("(Audio playback failed)")


# ─── Chat with OpenAI ──────────────────────────────────────────────────────
def chat(messages):
    """Send messages to ChatGPT and get response."""
    try:
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=messages,
            max_tokens=150,
            temperature=0.7
        )
        return response.choices[0].message['content'].strip()
    
    except openai.error.AuthenticationError:
        print("❌ OpenAI API Key is invalid or not set.\n")
        return ""
    
    except openai.error.RateLimitError:
        print("❌ Rate limit exceeded. Please wait a moment.\n")
        return ""
    
    except Exception as e:
        print(f"❌ Chat error: {e}\n")
        return ""


# ─── Server Status Check ──────────────────────────────────────────────────
def check_esp32_server():
    """Check if ESP32 server is available."""
    try:
        response = requests.get(f"{ESP32_SERVER_URL}/", timeout=2)
        return response.status_code == 200
    except:
        return False


# ─── Main Application ─────────────────────────────────────────────────────
def main():
    """Main chatbot loop."""
    print("\n" + "="*60)
    print("🤖 Enhanced Voice Chatbot with ESP32 Integration")
    print("="*60)
    
    if not openai.api_key:
        print("\n❌ Error: OPENAI_API_KEY not found in environment variables!")
        print("   Set it in your .env file or export it as an environment variable.")
        sys.exit(1)
    
    # Check ESP32 server availability
    esp32_available = check_esp32_server() if USE_ESP32 else False
    
    print("\n📋 Configuration:")
    print(f"   OpenAI API: {'✓ Configured' if openai.api_key else '✗ Not configured'}")
    print(f"   ESP32 Integration: {'✓ Enabled' if USE_ESP32 else '✗ Disabled'}")
    if USE_ESP32:
        print(f"   ESP32 Server: {'✓ Connected' if esp32_available else '✗ Not reachable'}")
        if not esp32_available:
            print(f"      (Run: cd local_server && python app.py)")
    
    messages = []  # Conversation history
    
    print("\n" + "─"*60)
    print("📝 Input Modes:")
    print("  (t)ext   - Type text message")
    print("  (m)ic    - Use microphone for voice input")
    if USE_ESP32:
        print("  (e)sp32  - Receive voice from ESP32 device")
    print("  (q)uit   - Exit chatbot")
    print("─"*60 + "\n")
    
    while True:
        try:
            options = "(t)ext/(m)ic"
            if USE_ESP32:
                options += "/(e)sp32"
            options += "/(q)uit"
            
            mode = input(f"Select input mode [{options}]: ").lower().strip()
            
            if mode in ["q", "quit", "exit"]:
                print("\n👋 Goodbye!\n")
                break
            
            user_input = ""
            
            if mode in ["m", "mic"]:
                user_input = get_voice_input_local()
            elif mode in ["e", "esp32"]:
                if not USE_ESP32:
                    print("❌ ESP32 integration is not enabled. Set USE_ESP32=true in .env\n")
                    continue
                user_input = get_voice_input_esp32()
            elif mode in ["t", "text"]:
                user_input = input("You: ").strip()
            else:
                print("❌ Invalid mode. Please try again.\n")
                continue
            
            if not user_input:
                print("⚠️  No input received. Please try again.\n")
                continue
            
            if user_input.lower() in ["exit", "quit"]:
                print("\n👋 Goodbye!\n")
                break
            
            # Add user message to history
            messages.append({"role": "user", "content": user_input})
            
            # Get AI response
            print("\n⏳ Processing...")
            reply = chat(messages)
            
            if reply:
                print(f"\n🤖 Bot: {reply}\n")
                messages.append({"role": "assistant", "content": reply})
                
                # Determine output device
                output_device = "both" if (USE_ESP32 and esp32_available) else "local"
                speak(reply, device=output_device)
            else:
                print("⚠️  Could not get a response. Please try again.\n")
                messages.pop()
        
        except KeyboardInterrupt:
            print("\n\n👋 Chat interrupted. Goodbye!\n")
            break
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            print(f"❌ An unexpected error occurred: {e}\n")


if __name__ == "__main__":
    main()