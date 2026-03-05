# ESP32 AI Voice Assistant Project

## Project Overview

This project implements a complete AI voice assistant system that can run on ESP32 hardware or be tested locally on a computer. The system records voice input, processes it through OpenAI's AI, and returns spoken responses.

## Features

- ESP32 MicroPython backend for hardware operation
- Local Python Flask server for testing
- Web interface for browser-based testing
- OpenAI integration for AI processing
- Speech recognition and text-to-speech
- I2S microphone and speaker support on ESP32

## Installation

1. Clone or download this repository.

2. Install Python dependencies:
   ```
   pip install -r requirements.txt
   ```

3. For ESP32 development, install MicroPython firmware on your ESP32 board.

## Environment Setup

1. Create a `.env` file in the root directory with your OpenAI API key:
   ```
   OPENAI_API_KEY=your_api_key_here
   SERVER_PORT=5000
   ```

2. For ESP32, update `esp32_backend/config.py` with your WiFi credentials and server IP.

## Running the Local Server

1. Navigate to the `local_server` directory:
   ```
   cd local_server
   ```

2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```

3. Run the Flask server:
   ```
   python app.py
   ```

4. Open your browser and go to `http://localhost:5000` to access the web interface.

## Testing Voice Assistant in Browser

1. Click the "Start Recording" button to record your voice.
2. Speak your query.
3. Click "Stop Recording" to send the audio to the server.
4. The AI response will be displayed as text and played as audio.

## Uploading Firmware to ESP32

1. Install MicroPython on your ESP32 board using tools like esptool or Thonny IDE.

2. Copy the files from `esp32_backend/` to your ESP32:
   - `boot.py`
   - `main.py`
   - `config.py`

3. Update `config.py` with your WiFi SSID, password, and the IP address of your local server.

4. Reset the ESP32 to run the code.

## Hardware Requirements and Wiring

### ESP32 Board
- ESP32 development board (e.g., ESP32-WROOM-32)

### Microphone (I2S MEMS)
- INMP441 or similar I2S microphone
- Wiring:
  - SCK → GPIO 14
  - WS → GPIO 15
  - SD → GPIO 32
  - VCC → 3.3V
  - GND → GND

### Speaker (MAX98357A I2S DAC)
- MAX98357A I2S amplifier module
- Wiring:
  - SCK → GPIO 26
  - WS → GPIO 25
  - SD → GPIO 33
  - VCC → 5V
  - GND → GND
  - Speaker connections as per module documentation

### Power Supply
- Ensure adequate power supply for ESP32, microphone, and speaker amplifier.

## Optional Features

- Wake word detection: Implement using additional libraries like Snowboy
- Streaming audio: Modify the code to stream audio in real-time
- Conversation memory: Store conversation history in a database
- Multilingual support: Use different TTS engines or OpenAI's multilingual capabilities
- Logging: Add logging to files for debugging

## Troubleshooting

- Ensure your OpenAI API key is valid and has sufficient credits.
- Check WiFi connection on ESP32.
- Verify I2S pin connections.
- Test the local server first before deploying to ESP32.

## License

This project is open-source. Use at your own risk.

Create a `.env` file in the project directory:

```env
OPENAI_API_KEY=sk-proj-your-actual-key-here
```

Get your API key from: https://platform.openai.com/api-keys

## Quick Start

This repository now contains two entry points:

1. **API server** (FastAPI) – used by ESP32 devices, web clients, or any HTTP consumer.
   ```bash
   python main.py    # launches FastAPI backend on localhost:8000
   ```
   The server will start at:
   - **API**: `http://localhost:8000`
   - **Documentation**: `http://localhost:8000/docs` (Interactive Swagger UI)
   - **ReDoc**: `http://localhost:8000/redoc` (Alternative documentation)

2. **Command-line chatbot** – a simple voice/text interface for local testing.
   ```bash
   python chat_cli.py
   ```
   You can switch between typing and speaking, and the assistant will reply
   in both text and audio.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check and API status |
| `POST` | `/api/chat` | Text-based chat conversation |
| `POST` | `/api/speak` | Convert text to speech (MP3 audio) |
| `POST` | `/api/chat-with-voice` | Chat + voice in one request |
| `POST` | `/api/reset` | Reset conversation history |
| `GET` | `/api/system-prompt` | Get current system prompt |
| `POST` | `/api/system-prompt` | Update system prompt |

_Use `python main.py` to start this API server._

### CLI Chatbot

You can also run the CLI client for direct PC interaction (without HTTP):

```bash
python chat_cli.py
```

Supported modes:
- `(t)` text input
- `(v)` voice input (requires microphone)
- `(q)` quit

Responses are spoken using offline `pyttsx3` and printed to the console.

## Usage Examples

### Chat Request

```bash
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Hello! How are you?",
    "temperature": 0.7,
    "max_tokens": 500
  }'
```

**Response:**

```json
{
  "response": "Hello! I'm doing well, thank you for asking. How can I help you today?"
}
```

### Text-to-Speech Request

```bash
curl -X POST "http://localhost:8000/api/speak" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Hello, this is AI speaking",
    "voice": "nova"
  }' \
  --output response.mp3
```

**Returns:** MP3 audio file

**Available voices:** `alloy`, `echo`, `fable`, `onyx`, `nova`, `shimmer`

### Combined Chat + Voice Request

```bash
curl -X POST "http://localhost:8000/api/chat-with-voice?voice=nova" \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Tell me a joke",
    "temperature": 0.7,
    "max_tokens": 200
  }'
```

**Response:**

```json
{
  "response": "Why did the AI cross the road? To optimize the path on the other side!",
  "audio": "//NExAAR4gHCQAА...",
  "audio_format": "mp3",
  "voice": "nova"
}
```

Note: The `audio` field contains base64-encoded MP3 data ready for decoding and playback.

## ESP32 Integration

For complete Arduino/C++ code examples and integration guide, see [ESP32_INTEGRATION.md](ESP32_INTEGRATION.md).

### Quick ESP32 Example

```cpp
#include <HTTPClient.h>
#include <ArduinoJson.h>

void sendMessage(String msg) {
    HTTPClient http;
    http.begin("http://192.168.1.100:8000/api/chat");
    http.addHeader("Content-Type", "application/json");
    
    StaticJsonDocument<512> doc;
    doc["message"] = msg;
    
    String json;
    serializeJson(doc, json);
    int code = http.POST(json);
    
    if (code == 200) {
        String response = http.getString();
        StaticJsonDocument<512> result;
        deserializeJson(result, response);
        Serial.println(result["response"].as<String>());
    }
    http.end();
}
```

## Configuration

Edit `main.py` to customize:

```python
MODEL = "gpt-4o-mini"              # OpenAI model
SYSTEM_PROMPT = "You are a..."     # System role/personality
MAX_MESSAGES = 20                  # Conversation history length
API_TIMEOUT = 30.0                 # Request timeout in seconds
```

## Project Structure

```
chatbot/
├── main.py                    # FastAPI backend application
├── requirements.txt           # Python dependencies
├── .env                       # OpenAI API key (git-ignored)
├── chatbot.log               # Application logs
├── README.md                 # This file
├── ESP32_INTEGRATION.md      # ESP32 integration guide
└── audio_cache/              # Temporary audio files
```

## Logging

The application logs to both console and `chatbot.log` file:

```
INFO - Starting FastAPI chatbot server...
INFO - OpenAI client initialized successfully
INFO - Chat successful - Tokens used: 145
```

## Error Handling

| Status Code | Meaning | Solution |
|---|---|---|
| 200 | Success | Request completed |
| 400 | Bad Request | Empty message or invalid parameters |
| 401 | Unauthorized | Invalid/incorrect OpenAI API key |
| 429 | Rate Limited | Wait before sending next request |
| 500 | Server Error | Internal error (check logs) |
| 503 | Service Unavailable | API key not configured |

## Performance Notes

- **Message size**: Keep messages under 4000 characters
- **Audio quality**: Uses `tts-1` model (fastest). Change to `tts-1-hd` for higher quality
- **Latency**: Average response time: 500ms - 2 seconds
- **Concurrent requests**: Can handle multiple requests efficiently

## Testing

### Using Python

```python
import requests

response = requests.post(
    "http://localhost:8000/api/chat",
    json={"message": "Hello!"}
)
print(response.json())
```

### Using JavaScript/Node.js

```javascript
const response = await fetch('http://localhost:8000/api/chat', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({message: 'Hello!'})
});
const data = await response.json();
console.log(data.response);
```

### Using Postman

1. Open Postman
2. Create new POST request
3. URL: `http://localhost:8000/api/chat`
4. Headers: `Content-Type: application/json`
5. Body (raw JSON):
```json
{
  "message": "Hello!",
  "temperature": 0.7,
  "max_tokens": 500
}
```

## Troubleshooting

### "API key not configured" Error

```bash
# Verify .env file exists and has your key
cat .env

# Restart the backend
python main.py
```

### Backend not reaching OpenAI

```bash
# Check your internet connection
ping api.openai.com

# Verify API key is valid
# Check your OpenAI account for usage/billing issues
```

### ESP32 Connection Issues

```cpp
// Add WiFi diagnostics to your ESP32 code
Serial.println(WiFi.macAddress());
Serial.println(WiFi.RSSI());  // Signal strength
```

## Advanced Usage

### Custom System Prompt

```bash
curl -X POST "http://localhost:8000/api/system-prompt" \
  -H "Content-Type: application/json" \
  -d '"You are a helpful assistant who speaks like Shakespeare"'
```

### Reset Conversation

```bash
curl -X POST "http://localhost:8000/api/reset"
```

### Check API Health

```bash
curl "http://localhost:8000/api/health"
```

Response:
```json
{
  "status": "healthy",
  "api_key_configured": true
}
```

## Deployment

### Local Network (Development)

```bash
python main.py
# Access from: http://<your-ip>:8000
```

### Public Server (Production)

Use deployment platforms like:
- **Heroku** - Free tier available
- **DigitalOcean** - Affordable VPS
- **AWS** - Scalable cloud
- **Render** - Modern deployment platform

Example Heroku deployment:
```bash
heroku login
heroku create your-chatbot-api
git push heroku main
```

Then use: `https://your-chatbot-api.herokuapp.com/api/chat`

## Security Considerations

1. **API Key**: Keep your OpenAI API key secret - don't commit to version control
2. **HTTPS**: Use HTTPS for production deployments
3. **Authentication**: Consider adding API keys for your own backend
4. **Rate Limiting**: Implement rate limiting for production use
5. **Input Validation**: The API validates all inputs by default

## Limitations

- OpenAI API usage is billed per token
- Rate limits apply based on your OpenAI account tier
- Maximum text length: ~4096 characters
- Voice synthesis has word count limitations

## License

MIT License - Feel free to use and modify

## Support

For issues or questions:
1. Check the [ESP32_INTEGRATION.md](ESP32_INTEGRATION.md) guide
2. Review logs in `chatbot.log`
3. Visit https://platform.openai.com/docs for API documentation
4. Check FastAPI docs at http://localhost:8000/docs while running

## Related Links

- OpenAI API: https://platform.openai.com/
- FastAPI: https://fastapi.tiangolo.com/
- ESP32 Arduino: https://github.com/espressif/arduino-esp32
- Uvicorn: https://www.uvicorn.org/
