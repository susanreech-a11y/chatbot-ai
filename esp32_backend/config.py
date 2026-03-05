# ESP32 AI Voice Assistant Backend
# config.py - Configuration variables

# WiFi credentials
WIFI_SSID = 'your_wifi_ssid'
WIFI_PASSWORD = 'your_wifi_password'

# API endpoint
API_URL = 'http://your-server-ip:5000/voice'

# I2S pins for microphone (adjust based on your setup)
MIC_I2S_ID = 0
MIC_SCK_PIN = 14
MIC_WS_PIN = 15
MIC_SD_PIN = 32
MIC_SAMPLE_RATE = 16000
MIC_BITS = 16
MIC_FORMAT = 0  # Mono

# I2S pins for speaker (MAX98357A)
SPK_I2S_ID = 1
SPK_SCK_PIN = 26
SPK_WS_PIN = 25
SPK_SD_PIN = 33
SPK_SAMPLE_RATE = 16000
SPK_BITS = 16
SPK_FORMAT = 0  # Mono

# Recording parameters
RECORD_DURATION = 5  # seconds