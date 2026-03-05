# Enhanced Voice Chatbot with ESP32 Integration

Complete setup guide for voice input/output and ESP32 device communication.

## Features

✓ **Local Voice Input** - Use your computer's microphone for speech recognition  
✓ **Voice Output** - AI responses spoken through speakers (text-to-speech)  
✓ **ESP32 Integration** - Receive voice input from ESP32 IoT devices  
✓ **ALSA Error Suppression** - Clean audio without console warnings  
✓ **Dual Mode Operation** - Seamless text and voice input modes  

---

## Setup Instructions

### 1. Install Dependencies

Ensure all required packages are installed:

```bash
pip install -r requirements.txt
```

Required packages:
- `speechrecognition` - Speech-to-text
- `pyttsx3` - Text-to-speech (offline)
- `gtts` - Google Text-to-Speech (fallback)
- `openai` - ChatGPT API
- `flask` - Web server for ESP32 communication
- `requests` - HTTP requests
- `pyaudio` - Audio I/O
- `python-dotenv` - Environment configuration

### 2. Configure Environment Variables

Edit `.env` file in the root directory:

```env
# OpenAI API Key (required)
OPENAI_API_KEY=your_api_key_here

# ESP32 Integration Settings
USE_ESP32=true                           # Enable ESP32 support
ESP32_SERVER_URL=http://localhost:5000   # Local server endpoint

# Local Server Settings
SERVER_PORT=5000                         # Flask server port
```

### 3. Test Microphone (Optional)

Check your audio devices:

```bash
python mic_diagnostics.py
```

---

## Usage

### Method 1: CLI with Microphone & Text Input

Run the enhanced chatbot:

```bash
python chat_cli.py
```

**Options at prompt:**
- `(t)ext` - Type a message
- `(m)ic` - Use microphone for voice input
- `(e)sp32` - Wait for voice input from ESP32 device (if enabled)
- `(q)uit` - Exit

**Example:**
```
🤖 Enhanced Voice Chatbot with ESP32 Integration
================================================

Select input mode [(t)ext/(m)ic/(e)sp32/(q)uit]: m
🎤 Listening... speak clearly into your microphone.
   (Adjusting for ambient noise...)
   Ready! Speak now...
   
✓ You said: what is the weather today

⏳ Processing...

🤖 Bot: I don't have real-time weather data, but you can check weather.com for current conditions.

🔊 Speaking response...
```

### Method 2: Terminal with Audio Terminal Interface

Run the advanced terminal interface:

```bash
python chat_terminal_sd.py
```

This version includes:
- Automatic microphone detection
- Better audio device handling
- Enhanced error messages
- Emoji-based visual feedback

### Method 3: Server-Based (for ESP32 Devices)

Start the local server:

```bash
cd local_server
python app.py
```

**Server will start on:** `http://localhost:5000`

**Available endpoints:**
- `POST /voice` - Process audio/text from ESP32
- `GET /get-audio-input` - Poll for audio input
- `POST /send-audio-input` - Receive text from ESP32
- `POST /play-audio` - Send audio to ESP32
- `GET /status` - Server health check
- `POST /reset` - Reset conversation history

---

## ESP32 Integration

### Connect ESP32 to Local Server

**ESP32 Configuration (MicroPython):**

1. Update `esp32_backend/config.py`:

```python
WIFI_SSID = 'your_wifi_ssid'
WIFI_PASSWORD = 'your_wifi_password'
API_URL = 'http://192.168.1.X:5000/voice'  # Your PC's IP
```

2. Upload to ESP32:

```bash
ampy --port /dev/ttyUSB0 put esp32_backend/main.py
ampy --port /dev/ttyUSB0 put esp32_backend/config.py
```

3. Run on ESP32:

```python
import main
main.main()
```

### How It Works

```
ESP32 Device          Local Server           OpenAI
   |                     |                     |
   | Record Audio        |                     |
   |-->--[POST /voice]-->|                     |
   |                     | Transcribe          |
   |                     | Generate Response   |
   |                     |-->--[Chat API]---->|
   |                     |<--[Response]-----<-|
   |<--[JSON + Audio]--<-|                     |
   |                     |                     |
   | Play Audio          |                     |
   |                     |                     |
```

---

## Audio Device Configuration

### List Available Microphones

```python
import speech_recognition as sr
for index, mic_name in enumerate(sr.Microphone.list_microphone_indexes()):
    print(f"{index}: {mic_name}")
```

### Select Specific Microphone

The CLI will prompt you if multiple microphones are detected. You can also modify the device index:

```bash
# In chat_cli.py, change device_index in get_voice_input_local()
user_input = get_voice_input_local(device_index=1)  # Use microphone index 1
```

---

## Troubleshooting

### ALSA Library Errors

**Problem:** See errors like `Unknown PCM cards.pcm.rear`

**Solution:** This is normal on systems with limited audio hardware. The chatbot automatically suppresses these harmless warnings using ctypes magic. If you still see them, the audio should still work fine.

### No Speech Detected

**Problem:** "No speech detected. Make sure your microphone is not muted..."

**Solutions:**
1. Check microphone is plugged in and not muted
2. Speak louder and clearer
3. Reduce background noise
4. Run `python mic_diagnostics.py` to test microphone
5. Adjust energy threshold in code:
   ```python
   recognizer.energy_threshold = 4000  # Default
   recognizer.energy_threshold = 3000  # More sensitive
   recognizer.energy_threshold = 5000  # Less sensitive
   ```

### Cannot Connect to ESP32 Server

**Problem:** "Cannot connect to ESP32 server at http://localhost:5000"

**Solutions:**
1. Start the server: `cd local_server && python app.py`
2. Check if running: `curl http://localhost:5000`
3. Verify port isn't already in use: `lsof -i :5000`
4. Disable ESP32 if not using: Set `USE_ESP32=false` in `.env`

### Speech Recognition Timeout

**Problem:** "No speech detected within the timeout period"

**Solutions:**
1. Speak louder and clearer
2. Increase timeout in code:
   ```python
   audio = recognizer.listen(source, timeout=15, phrase_time_limit=20)
   ```
3. Reduce ambient noise: `recognizer.adjust_for_ambient_noise(source, duration=2.0)`

### API Key Issues

**Problem:** "OpenAI API Key is invalid or not set"

**Solutions:**
1. Verify `.env` has valid API key
2. Reload environment: `source activate` (if using venv)
3. Test key: `echo $OPENAI_API_KEY`
4. Regenerate key from OpenAI dashboard

---

## Performance Tips

1. **Faster Responses:**
   - Reduce `max_tokens` in `chat()` function (default: 150)
   - Use `gpt-3.5-turbo` model (faster than `gpt-4`)

2. **Better Audio Quality:**
   - Use 16kHz sample rate for speech recognition
   - Record in quiet environment
   - Use quality microphone

3. **ESP32 Optimization:**
   - Keep recordings under 15 seconds
   - Compress audio before sending
   - Use WiFi 5GHz for faster connection

---

## File Structure

```
.
├── chat_cli.py                 # Main CLI with voice + ESP32
├── chat_terminal_sd.py         # Advanced terminal interface
├── local_server/
│   ├── app.py                  # Flask server for ESP32 integration
│   ├── requirements.txt
│   └── templates/
├── esp32_backend/
│   ├── main.py                 # ESP32 firmware
│   ├── config.py               # ESP32 configuration
│   └── requirements.txt
├── .env                        # Configuration (OpenAI API key, etc)
├── requirements.txt            # Python dependencies
└── README.md                   # Project documentation
```

---

## Testing

### Test Text Input
```bash
python chat_cli.py
> (t)ext
> You: Hello
> Bot: [response with audio]
```

### Test Microphone Input
```bash
python chat_cli.py
> (m)ic
> [Speak into microphone]
> Bot: [response with audio]
```

### Test Server
```bash
curl http://localhost:5000
# Returns: Server status JSON
```

### Test Voice Processing
```bash
curl -X POST http://localhost:5000/voice \
  -H "Content-Type: application/json" \
  -d '{"text": "Hello"}'
# Returns: JSON with AI response + base64 audio
```

---

## Advanced Configuration

### Environment Variables

```env
# Required
OPENAI_API_KEY=sk-...

# Optional - ESP32 Integration
USE_ESP32=true|false
ESP32_SERVER_URL=http://localhost:5000
SERVER_PORT=5000

# Optional - Audio Settings
AUDIO_TIMEOUT=10          # Seconds to wait for speech
PHRASE_TIME_LIMIT=15      # Max recording length
ENERGY_THRESHOLD=4000     # Microphone sensitivity
SPEECH_RATE=150           # Words per minute
```

### Custom System Prompt

Modify the system message to change bot personality:

```python
# In chat_cli.py
messages = [{"role": "system", "content": "You are a helpful assistant."}]
```

---

## Security Notes

⚠️ **Important:**

1. **Never commit API keys!** Use `.env` file and add to `.gitignore`
2. **HTTPS for production:** Use SSL certificates for ESP32 communication
3. **Firewall:** Restrict access to port 5000 on production servers
4. **Audio privacy:** Be aware microphone is actively listening
5. **API costs:** Monitor OpenAI usage to avoid unexpected charges

---

## Support & Debugging

### Enable Debug Logging

```bash
export DEBUG=True
python chat_cli.py
```

### Check Audio Devices

```bash
python -c "import speech_recognition; print(speech_recognition.Microphone.list_microphone_indexes())"
```

### Test Server Response Time

```bash
time curl http://localhost:5000/status
```

### Monitor Conversation History

```python
# In Flask app
from flask import session
print(conversation_history)
```

---

**Last Updated:** March 5, 2026  
**Version:** 2.0 - Voice I/O with ESP32 Integration
