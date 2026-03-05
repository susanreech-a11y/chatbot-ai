"""
Enhanced Terminal Chatbot with Voice Input - ALSA Error Fixes
Improved voice input with proper audio device detection and ALSA error suppression
"""

from dotenv import load_dotenv
import os
import sys
import logging
import openai
import speech_recognition as sr
import pyttsx3
import warnings

# ─── ALSA Error Suppression ────────────────────────────────────────────────
# Suppress ALSA library warnings about missing PCM configurations
# These are benign warnings that don't affect functionality
import ctypes
from ctypes.util import find_library

# Load and mute ALSA error handler
try:
    ERROR_HANDLER_FUNC = ctypes.CFUNCTYPE(ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, 
                                          ctypes.c_int, ctypes.c_char_p, ctypes.c_char_p)
    def py_error_handler(filename, line, function, err, fmt):
        return 0
    c_error_handler = ERROR_HANDLER_FUNC(py_error_handler)
    
    asound = ctypes.cdll.LoadLibrary(find_library('asound'))
    asound.snd_lib_error_set_handler(c_error_handler)
except (OSError, AttributeError, TypeError):
    # ALSA library not available on this system
    pass

# Suppress other warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)

# ─── Configuration ────────────────────────────────────────────────────────
load_dotenv()
openai.api_key = os.getenv("OPENAI_API_KEY")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize speech engines once
recognizer = sr.Recognizer()
recognizer.dynamic_energy_threshold = True
engine = pyttsx3.init()
engine.setProperty('rate', 150)  # Speech rate


# ─── Audio Device Detection ───────────────────────────────────────────────
def detect_microphones():
    """Detect available microphones and return list with details."""
    mics = []
    try:
        for index, name in enumerate(sr.Microphone.list_microphone_indexes()):
            try:
                with sr.Microphone(device_index=index) as source:
                    mics.append({"index": index, "name": name, "working": True})
            except Exception as e:
                logger.debug(f"Microphone {index} ({name}) not accessible: {e}")
                mics.append({"index": index, "name": name, "working": False})
    except Exception as e:
        logger.warning(f"Could not enumerate microphones: {e}")
    
    return mics


def select_microphone():
    """Let user select a microphone if multiple are available."""
    mics = detect_microphones()
    
    if not mics:
        logger.error("No microphones detected!")
        return 0
    
    if len(mics) == 1:
        logger.info(f"Using microphone: {mics[0]['name']}")
        return mics[0]['index']
    
    # Multiple mics available - let user choose
    print("\n┌─ Available Microphones ─────────────────────────────┐")
    for mic in mics:
        status = "✓" if mic['working'] else "✗"
        print(f"│ [{status}] {mic['index']}: {mic['name']}")
    print("└─────────────────────────────────────────────────────┘")
    
    while True:
        try:
            choice = input("Select microphone index (default 0): ").strip()
            if not choice:
                return 0
            idx = int(choice)
            if 0 <= idx < len(mics):
                return idx
            print(f"Please select a valid index between 0 and {len(mics)-1}")
        except ValueError:
            print("Please enter a valid number")


# ─── Voice Input Function ─────────────────────────────────────────────────
def get_voice_input(device_index=0, timeout=10, phrase_time_limit=15):
    """Record from microphone and transcribe via Google STT with robust error handling.
    
    Args:
        device_index: microphone device index (default: 0 for first mic)
        timeout: seconds to wait for speech to start (default: 10)
        phrase_time_limit: max seconds of audio to capture (default: 15)
    
    Returns:
        Recognized text, or empty string on error
    """
    try:
        with sr.Microphone(device_index=device_index) as source:
            print("\n🎤 Listening... speak clearly into your microphone.")
            print("   (Adjusting for ambient noise...)")
            
            # Adjust for ambient noise briefly
            recognizer.adjust_for_ambient_noise(source, duration=1.0)
            recognizer.energy_threshold = 4000  # Adjust sensitivity
            
            print("   Ready! Speak now...")
            
            # Capture audio with timeouts
            try:
                audio = recognizer.listen(
                    source, 
                    timeout=timeout, 
                    phrase_time_limit=phrase_time_limit
                )
            except sr.WaitTimeoutError:
                print("❌ No speech detected within the timeout period.")
                print("   Make sure your microphone is not muted and speak loudly.")
                return ""
        
        # Attempt speech recognition with Google API
        print("   Processing audio...")
        text = recognizer.recognize_google(audio)
        print(f"\n✓ You said: {text}")
        return text
    
    except sr.UnknownValueError:
        print("❌ Could not understand your speech.")
        print("   Please speak more clearly and try again.")
        return ""
    
    except sr.RequestError as e:
        print(f"❌ Speech recognition service error (network issue):")
        print(f"   {e}")
        print("   Make sure you have an internet connection.")
        return ""
    
    except OSError as e:
        print(f"❌ Audio device error: {e}")
        print("   Check that your microphone is connected and not in use by another app.")
        return ""
    
    except Exception as e:
        print(f"❌ Unexpected microphone error: {e}")
        print("   Check that your microphone is properly configured.")
        return ""


# ─── Text-to-Speech ───────────────────────────────────────────────────────
def speak(text: str):
    """Speak out text using offline pyttsx3 engine."""
    try:
        print(f"\n🔊 Speaking response...\n")
        engine.say(text)
        engine.runAndWait()
    except Exception as e:
        logger.warning(f"Text-to-speech error: {e}")
        print("(Audio playback failed, but response is ready above)")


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
        print("❌ OpenAI API Key is invalid or not set.")
        return ""
    except openai.error.RateLimitError:
        print("❌ Rate limit exceeded. Please wait a moment.")
        return ""
    except Exception as e:
        print(f"❌ Chat error: {e}")
        return ""


# ─── Main Application ──────────────────────────────────────────────────────
def main():
    """Main chatbot loop."""
    print("\n" + "="*55)
    print("🤖 Enhanced Voice-Enabled Chatbot")
    print("="*55)
    
    if not openai.api_key:
        print("\n❌ Error: OPENAI_API_KEY not found in environment variables!")
        print("   Set it in your .env file or export it as an environment variable.")
        sys.exit(1)
    
    print("\nStarting voice input setup...")
    device_index = select_microphone()
    
    messages = []  # Conversation history
    
    print("\n" + "─"*55)
    print("Commands:")
    print("  (t)ext  - Enter text message")
    print("  (v)oice - Use voice input")
    print("  (q)uit  - Exit chatbot")
    print("─"*55 + "\n")
    
    while True:
        try:
            mode = input("Select input mode [(t)ext/(v)oice/(q)uit]: ").lower().strip()
            
            if mode in ["q", "quit", "exit"]:
                print("\n👋 Goodbye!\n")
                break
            
            user_input = ""
            
            if mode == "v":
                user_input = get_voice_input(device_index=device_index)
            elif mode in ["t", "text"]:
                user_input = input("You: ").strip()
            else:
                print("❌ Invalid mode. Please select (t)ext, (v)oice, or (q)uit.\n")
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
                
                # Add bot response to history
                messages.append({"role": "assistant", "content": reply})
                
                # Play audio response
                speak(reply)
            else:
                print("⚠️  Could not get a response. Please try again.\n")
                # Remove the message if we couldn't get a response
                messages.pop()
        
        except KeyboardInterrupt:
            print("\n\n👋 Chat interrupted. Goodbye!\n")
            break
        except Exception as e:
            logger.error(f"Unexpected error: {e}")
            print(f"❌ An unexpected error occurred: {e}\n")


if __name__ == "__main__":
    main()

