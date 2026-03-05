# ESP32 AI Voice Assistant Backend
# main.py - Main application logic

import machine
import time
import urequests
from config import *
from machine import I2S, Pin

def record_audio(duration):
    # Initialize I2S for microphone
    mic = I2S(MIC_I2S_ID,
              sck=Pin(MIC_SCK_PIN),
              ws=Pin(MIC_WS_PIN),
              sd=Pin(MIC_SD_PIN),
              mode=I2S.RX,
              bits=MIC_BITS,
              format=MIC_FORMAT,
              rate=MIC_SAMPLE_RATE,
              ibuf=1024)
    
    # Buffer for audio data
    audio_buffer = bytearray(duration * MIC_SAMPLE_RATE * MIC_BITS // 8)
    
    # Record audio
    num_read = mic.readinto(audio_buffer)
    print('Recorded {} bytes'.format(num_read))
    
    mic.deinit()
    return audio_buffer[:num_read]

def send_audio_to_server(audio_data):
    try:
        headers = {'Content-Type': 'application/octet-stream'}
        response = urequests.post(API_URL, data=audio_data, headers=headers)
        return response.json()
    except Exception as e:
        print('Error sending audio:', e)
        return None

def play_audio(audio_data):
    # Initialize I2S for speaker
    speaker = I2S(SPK_I2S_ID,
                  sck=Pin(SPK_SCK_PIN),
                  ws=Pin(SPK_WS_PIN),
                  sd=Pin(SPK_SD_PIN),
                  mode=I2S.TX,
                  bits=SPK_BITS,
                  format=SPK_FORMAT,
                  rate=SPK_SAMPLE_RATE,
                  ibuf=1024)
    
    # Play audio
    speaker.write(audio_data)
    
    speaker.deinit()

def main():
    while True:
        print('Recording audio...')
        audio_data = record_audio(RECORD_DURATION)
        
        print('Sending to server...')
        response = send_audio_to_server(audio_data)
        
        if response:
            print('Response:', response['text'])
            if 'audio' in response:
                print('Playing response...')
                play_audio(response['audio'])
        
        time.sleep(1)  # Wait before next recording

if __name__ == '__main__':
    main()