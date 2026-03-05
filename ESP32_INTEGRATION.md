# ESP32 AI Chatbot API Integration Guide

This guide shows how to integrate the FastAPI AI Chatbot backend with your ESP32 device.

## Backend Features

The FastAPI backend provides the following endpoints:

- **`POST /api/chat`** - Text-based chatbot endpoint
- **`POST /api/speak`** - Text-to-speech (returns MP3 audio)
- **`POST /api/chat-with-voice`** - Combined chat + voice endpoint
- **`GET /api/health`** - Health check
- **`POST /api/reset`** - Reset conversation history

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure OpenAI API Key

Create a `.env` file in the project directory:

```env
OPENAI_API_KEY=your-api-key-here
```

Get your API key from: https://platform.openai.com/api-keys

### 3. Start the Backend

```bash
python main.py
```

The server will start at `http://localhost:8000`

Access the interactive API documentation at: `http://localhost:8000/docs`

## ESP32 Integration Examples

### 1. Text Chat Request (Arduino/C++)

```cpp
#include <HTTPClient.h>
#include <WiFi.h>
#include <ArduinoJson.h>

// Configuration
const char* BACKEND_URL = "http://192.168.1.100:8000/api/chat";
const char* SSID = "your-wifi-ssid";
const char* PASSWORD = "your-wifi-password";

void sendChatMessage(String message) {
    HTTPClient http;
    
    // Create JSON request body
    StaticJsonDocument<512> doc;
    doc["message"] = message;
    doc["temperature"] = 0.7;
    doc["max_tokens"] = 500;
    
    String jsonString;
    serializeJson(doc, jsonString);
    
    // Send POST request
    http.begin(BACKEND_URL);
    http.addHeader("Content-Type", "application/json");
    
    int httpResponseCode = http.POST(jsonString);
    
    if (httpResponseCode == 200) {
        String response = http.getString();
        
        // Parse response
        StaticJsonDocument<512> responseDoc;
        deserializeJson(responseDoc, response);
        
        String aiResponse = responseDoc["response"];
        Serial.println("AI Response: " + aiResponse);
    } else {
        Serial.println("Error: " + String(httpResponseCode));
    }
    
    http.end();
}

void setup() {
    Serial.begin(115200);
    WiFi.begin(SSID, PASSWORD);
    
    // Wait for WiFi connection
    while (WiFi.status() != WL_CONNECTED) {
        delay(500);
        Serial.print(".");
    }
    Serial.println("Connected!");
}

void loop() {
    // Example: Send a message
    sendChatMessage("Hello, how are you?");
    delay(5000);
}
```

### 2. Text-to-Speech Request (Arduino/C++)

```cpp
#include <HTTPClient.h>
#include <WiFi.h>
#include <ArduinoJson.h>

// Configuration
const char* BACKEND_URL = "http://192.168.1.100:8000/api/speak";

void requestSpeech(String text, String voice = "alloy") {
    HTTPClient http;
    
    // Create JSON request body
    StaticJsonDocument<512> doc;
    doc["text"] = text;
    doc["voice"] = voice;  // Options: alloy, echo, fable, onyx, nova, shimmer
    
    String jsonString;
    serializeJson(doc, jsonString);
    
    // Send POST request
    http.begin(BACKEND_URL);
    http.addHeader("Content-Type", "application/json");
    
    int httpResponseCode = http.POST(jsonString);
    
    if (httpResponseCode == 200) {
        // Response is MP3 audio file
        // Save to SPIFFS, SD card, or stream directly to audio codec
        String audioData = http.getString();
        Serial.println("Received audio data: " + String(audioData.length()) + " bytes");
        
        // TODO: Implement audio playback using your audio codec
        // Example uses: I2S interface with MAX98357A or similar
        
    } else {
        Serial.println("Error: " + String(httpResponseCode));
    }
    
    http.end();
}

void setup() {
    Serial.begin(115200);
    WiFi.begin(SSID, PASSWORD);
    
    while (WiFi.status() != WL_CONNECTED) {
        delay(500);
    }
    Serial.println("Connected!");
}

void loop() {
    // Request speech synthesis
    requestSpeech("Hello, this is a test message", "alloy");
    delay(5000);
}
```

### 3. Combined Chat + Voice Request (Arduino/C++)

```cpp
#include <HTTPClient.h>
#include <WiFi.h>
#include <ArduinoJson.h>

const char* BACKEND_URL = "http://192.168.1.100:8000/api/chat-with-voice";

void chatWithVoice(String message, String voice = "alloy") {
    HTTPClient http;
    String fullURL = String(BACKEND_URL) + "?voice=" + voice;
    
    // Create JSON request body
    StaticJsonDocument<512> doc;
    doc["message"] = message;
    doc["temperature"] = 0.7;
    doc["max_tokens"] = 500;
    
    String jsonString;
    serializeJson(doc, jsonString);
    
    // Send POST request
    http.begin(fullURL);
    http.addHeader("Content-Type", "application/json");
    
    int httpResponseCode = http.POST(jsonString);
    
    if (httpResponseCode == 200) {
        String response = http.getString();
        
        // Parse response
        StaticJsonDocument<1024> responseDoc;
        deserializeJson(responseDoc, response);
        
        String textResponse = responseDoc["response"];
        String audioB64 = responseDoc["audio"];  // Base64-encoded MP3
        String audioFormat = responseDoc["audio_format"];  // "mp3"
        
        Serial.println("AI Response: " + textResponse);
        Serial.println("Audio Length: " + String(audioB64.length()) + " bytes");
        
        // TODO: Decode base64 and play audio
        
    } else {
        Serial.println("Error: " + String(httpResponseCode));
    }
    
    http.end();
}

void setup() {
    Serial.begin(115200);
    WiFi.begin(SSID, PASSWORD);
    
    while (WiFi.status() != WL_CONNECTED) {
        delay(500);
    }
}

void loop() {
    chatWithVoice("Tell me a joke", "nova");
    delay(5000);
}
```

### 4. Health Check Request

```cpp
void checkBackendHealth() {
    HTTPClient http;
    http.begin("http://192.168.1.100:8000/api/health");
    
    int httpResponseCode = http.GET();
    
    if (httpResponseCode == 200) {
        String response = http.getString();
        
        StaticJsonDocument<256> doc;
        deserializeJson(doc, response);
        
        String status = doc["status"];
        bool apiConfigured = doc["api_key_configured"];
        
        Serial.println("Backend Status: " + status);
        Serial.println("API Key Configured: " + String(apiConfigured ? "Yes" : "No"));
    } else {
        Serial.println("Backend is not responding");
    }
    
    http.end();
}
```

### 5. Reset Conversation History

```cpp
void resetConversation() {
    HTTPClient http;
    http.begin("http://192.168.1.100:8000/api/reset");
    
    int httpResponseCode = http.POST("");
    
    if (httpResponseCode == 200) {
        Serial.println("Conversation reset successfully");
    } else {
        Serial.println("Error: " + String(httpResponseCode));
    }
    
    http.end();
}
```

## API Response Examples

### Chat Response

```json
{
    "response": "Hello! I'm doing great, thank you for asking. How can I help you today?"
}
```

### Chat with Voice Response

```json
{
    "response": "The capital of France is Paris.",
    "audio": "//NExAAR4gHCQAA...",
    "audio_format": "mp3",
    "voice": "alloy"
}
```

### Health Check Response

```json
{
    "status": "healthy",
    "api_key_configured": true
}
```

## Voice Options

Available voices for TTS:

- **alloy** - Default, neutral voice
- **echo** - Echo-like voice
- **fable** - Dramatic storytelling voice
- **onyx** - Deep, male voice
- **nova** - Warm, friendly voice
- **shimmer** - Bright, energetic voice

## Network Configuration

### Local Network (Development)

For development on a local network, use the computer's local IP address:

```bash
# Find your computer's IP address
# On Linux/Mac:
ifconfig | grep "inet "

# On Windows:
ipconfig
```

Then use: `http://192.168.x.x:8000`

### Public Network (Production)

For remote ESP32 devices, you'll need to:

1. Deploy the backend to a public server (e.g., AWS, Heroku, DigitalOcean)
2. Use HTTPS for secure communication
3. Consider implementing authentication (API keys, JWT tokens)

Example production setup:

```cpp
const char* BACKEND_URL = "https://api.yourdomain.com/api/chat";
```

## Error Handling (ESP32)

```cpp
void chatWithErrorHandling(String message) {
    HTTPClient http;
    http.begin("http://192.168.1.100:8000/api/chat");
    http.addHeader("Content-Type", "application/json");
    
    StaticJsonDocument<512> doc;
    doc["message"] = message;
    String jsonString;
    serializeJson(doc, jsonString);
    
    int httpResponseCode = http.POST(jsonString);
    
    switch (httpResponseCode) {
        case 200:
            Serial.println("Success");
            break;
        case 400:
            Serial.println("Bad Request - Empty message or invalid parameters");
            break;
        case 429:
            Serial.println("Rate Limited - Wait before sending next request");
            break;
        case 503:
            Serial.println("Service Unavailable - API key not configured");
            break;
        case -1:
            Serial.println("Connection Error - Backend not reachable");
            break;
        default:
            Serial.println("Error: " + String(httpResponseCode));
    }
    
    http.end();
}
```

## Performance Considerations

1. **Message Size**: Keep messages under 4000 characters for best performance
2. **Rate Limiting**: OpenAI may rate limit requests. Implement exponential backoff
3. **Audio Streaming**: Large audio files may take time. Consider timeout values
4. **Memory**: ESP32 has limited RAM. Be careful with large JSON responses

## Testing the Backend

### Using cURL (Command Line)

```bash
# Test chat endpoint
curl -X POST "http://localhost:8000/api/chat" \
  -H "Content-Type: application/json" \
  -d '{"message":"Hello","temperature":0.7,"max_tokens":500}'

# Test TTS endpoint
curl -X POST "http://localhost:8000/api/speak" \
  -H "Content-Type: application/json" \
  -d '{"text":"Hello world","voice":"alloy"}' \
  --output response.mp3

# Test health check
curl "http://localhost:8000/api/health"

# Test combined endpoint
curl -X POST "http://localhost:8000/api/chat-with-voice?voice=nova" \
  -H "Content-Type: application/json" \
  -d '{"message":"Tell me a joke","temperature":0.7,"max_tokens":200}'
```

### Using Python

```python
import requests
import json

# Configuration
BACKEND_URL = "http://localhost:8000"

# Test chat
response = requests.post(
    f"{BACKEND_URL}/api/chat",
    json={
        "message": "Hello, how are you?",
        "temperature": 0.7,
        "max_tokens": 500
    }
)
print("Chat Response:", response.json())

# Test TTS
response = requests.post(
    f"{BACKEND_URL}/api/speak",
    json={
        "text": "Hello world",
        "voice": "alloy"
    }
)
with open("output.mp3", "wb") as f:
    f.write(response.content)
print("Audio saved to output.mp3")

# Test combined
response = requests.post(
    f"{BACKEND_URL}/api/chat-with-voice?voice=nova",
    json={
        "message": "Tell me a joke",
        "temperature": 0.7,
        "max_tokens": 200
    }
)
data = response.json()
print("Response:", data["response"])
print("Audio (base64):", data["audio"][:50] + "...")  # First 50 chars
```

## Troubleshooting

### "Connection refused" Error

- Ensure the backend is running: `python main.py`
- Check firewall settings
- Verify the IP address and port are correct

### "API key not configured" Error

- Verify `.env` file exists with `OPENAI_API_KEY`
- Restart the backend after updating `.env`

### "Rate limit exceeded" Error

- Add delay between requests
- Implement exponential backoff retry logic

### Audio Quality Issues

- The `tts-1` model is lowest latency. Use `tts-1-hd` for higher quality (slower)
- Modify the model in `main.py` line with `client.audio.speech.create(model="tts-1-hd", ...)`

## Additional Resources

- FastAPI Documentation: https://fastapi.tiangolo.com/
- OpenAI API Documentation: https://platform.openai.com/docs/
- ESP32 WiFi Examples: https://github.com/espressif/arduino-esp32/tree/master/libraries/WiFi/examples
- ArduinoJSON Library: https://arduinojson.org/
