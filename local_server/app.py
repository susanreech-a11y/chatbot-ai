# Local Python Server
# app.py - Flask backend for voice processing with ESP32 integration

from flask import Flask, request, jsonify
import speech_recognition as sr
from gtts import gTTS
import openai
import os
from dotenv import load_dotenv
import io
import base64
import logging
import threading
import queue

load_dotenv()

app = Flask(__name__)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# persistent conversation history shared across requests (could be extended
# to per-session using cookies or client identifiers)
conversation_history = []

# Audio input queue for ESP32 devices
audio_input_queue = queue.Queue()
latest_audio_input = None

@app.route("/")
def home():
    return jsonify({
        "status": "AI Voice Assistant Server Running",
        "endpoints": {
            "POST /voice": "Process audio or text from ESP32/CLI and return AI response",
            "GET /get-audio-input": "Get latest audio input from ESP32",
            "POST /play-audio": "Send audio to ESP32 for playback",
            "POST /reset": "Reset conversation history",
            "GET /status": "Get server status"
        }
    })

openai.api_key = os.getenv('OPENAI_API_KEY')

@app.route('/voice', methods=['POST'])
def process_voice():
    """Process audio/text input and return AI response with voice output."""
    try:
        if request.is_json:
            # Text input
            data = request.get_json()
            text = data.get('text', '')
            source = data.get('source', 'unknown')
        else:
            # Audio input
            audio_data = request.data
            source = 'esp32' if request.headers.get('X-Device-Type') == 'esp32' else 'local'
            
            # Convert audio to text
            recognizer = sr.Recognizer()
            audio_file = sr.AudioFile(io.BytesIO(audio_data))
            with audio_file as src:
                audio = recognizer.record(src)
            text = recognizer.recognize_google(audio)
            logger.info(f"Transcribed from {source}: {text}")
        
        # update conversation history
        conversation_history.append({"role": "user", "content": text})
        logger.info(f"User ({source}): {text}")

        # Send to OpenAI
        response = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=conversation_history,
            max_tokens=150
        )
        ai_response = response.choices[0].message.content
        conversation_history.append({"role": "assistant", "content": ai_response})
        logger.info(f"Assistant: {ai_response}")

        # Convert AI response to speech
        audio_bytes = generate_speech(ai_response)
        audio_base64 = base64.b64encode(audio_bytes).decode('utf-8')

        return jsonify({
            'text': ai_response,
            'audio': audio_base64,
            'source': source
        })
    
    except sr.UnknownValueError:
        error_msg = "Could not understand the audio. Please speak clearly."
        logger.warning(error_msg)
        return jsonify({'error': error_msg}), 400
    
    except sr.RequestError as e:
        error_msg = f"Speech recognition service error: {e}"
        logger.error(error_msg)
        return jsonify({'error': error_msg}), 503
    
    except Exception as e:
        logger.error(f"Error processing voice: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/get-audio-input', methods=['GET'])
def get_audio_input():
    """Get latest audio input from ESP32 device.
    
    This is a polling endpoint - in production you'd use WebSockets or streaming.
    """
    try:
        global latest_audio_input
        
        if latest_audio_input:
            data = latest_audio_input
            latest_audio_input = None
            return jsonify({
                'status': 'success',
                'text': data['text'],
                'device': 'esp32'
            })
        else:
            return jsonify({
                'status': 'waiting',
                'message': 'No audio input received yet'
            }), 204
    
    except Exception as e:
        logger.error(f"Error getting audio input: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/send-audio-input', methods=['POST'])
def send_audio_input():
    """Receive transcribed audio input from ESP32 device."""
    try:
        global latest_audio_input
        
        data = request.get_json()
        text = data.get('text', '')
        
        if not text:
            return jsonify({'error': 'No text provided'}), 400
        
        latest_audio_input = {
            'text': text,
            'device': 'esp32',
            'timestamp': __import__('datetime').datetime.now().isoformat()
        }
        
        logger.info(f"Received audio input from ESP32: {text}")
        
        return jsonify({
            'status': 'success',
            'message': 'Audio input received'
        })
    
    except Exception as e:
        logger.error(f"Error receiving audio input: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/play-audio', methods=['POST'])
def play_audio():
    """Send audio to ESP32 for playback.
    
    Expects JSON with base64-encoded audio.
    """
    try:
        data = request.get_json()
        audio_b64 = data.get('audio', '')
        
        if not audio_b64:
            return jsonify({'error': 'No audio data provided'}), 400
        
        # Here you would send the audio to the ESP32 device
        # For now, we'll just acknowledge receipt
        logger.info("Audio playback command sent to ESP32")
        
        return jsonify({
            'status': 'success',
            'message': 'Audio sent to ESP32 for playback'
        })
    
    except Exception as e:
        logger.error(f"Error sending audio to ESP32: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/status', methods=['GET'])
def status():
    """Get server status and statistics."""
    return jsonify({
        'status': 'running',
        'conversation_length': len(conversation_history),
        'api_configured': bool(openai.api_key),
        'endpoints': {
            'voice': 'POST /voice',
            'audio_input': 'GET /get-audio-input, POST /send-audio-input',
            'audio_output': 'POST /play-audio',
            'reset': 'POST /reset'
        }
    })


@app.route('/reset', methods=['POST'])
def reset():
    """Reset the conversation history back to an empty list."""
    global conversation_history
    conversation_history = []
    logger.info("Conversation history reset")
    return jsonify({'status': 'reset'})


def generate_speech(text: str) -> bytes:
    """Generate speech from text.
    
    Tries offline pyttsx3 first, falls back to gTTS.
    """
    try:
        import pyttsx3
        engine = pyttsx3.init()
        engine.setProperty('rate', 150)
        tmp_path = "/tmp/tts_output.mp3"
        engine.save_to_file(text, tmp_path)
        engine.runAndWait()
        with open(tmp_path, "rb") as f:
            return f.read()
    
    except Exception as e:
        logger.debug(f"Offline TTS failed: {e}, using gTTS fallback")
        try:
            tts = gTTS(text, lang='en')
            audio_buffer = io.BytesIO()
            tts.write_to_fp(audio_buffer)
            audio_buffer.seek(0)
            return audio_buffer.read()
        except Exception as e2:
            logger.error(f"gTTS also failed: {e2}")
            raise


if __name__ == '__main__':
    port = int(os.getenv('SERVER_PORT', 5000))
    logger.info(f"Starting AI Voice Assistant Server on port {port}")
    app.run(host='0.0.0.0', port=port, debug=False)