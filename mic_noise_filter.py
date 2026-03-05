#!/usr/bin/env python3
"""
mic_noise_filter.py - Audio capture, noise filtering, and speech recognition script

This script captures audio from a microphone, performs automatic noise calibration,
filters background noise, and converts speech to text using Google's Speech Recognition API.
It can be adapted for ESP32-based microphones.

Features:
- Automatic noise calibration to set microphone sensitivity
- Speech capture with noise filtering (up to 10 seconds)
- Speech-to-text conversion using Google Speech Recognition
- Manual noise reduction workflow using Sox (optional)

Requirements:
- Python 3.x
- speech_recognition
- pyaudio
- Sox (for manual noise reduction)
- Google Speech Recognition API access

Usage:
python mic_noise_filter.py
"""

import speech_recognition as sr
import pyaudio
import wave
import audioop
import time
import subprocess
import os
import sys

# Configuration
CHUNK = 1024
FORMAT = pyaudio.paInt16
CHANNELS = 1  # Mono
RATE = 16000
RECORD_SECONDS_CALIBRATION = 3  # Seconds to calibrate noise
RECORD_SECONDS_MAX = 10  # Max seconds for speech recording
SILENCE_THRESHOLD_FACTOR = 1.5  # Multiplier for noise threshold
SILENCE_DURATION = 2  # Seconds of silence to stop recording

# Sox paths (adjust if needed)
SOX_PATH = 'sox'
ARECORD_PATH = 'arecord'
APLAY_PATH = 'aplay'

def calibrate_noise():
    """
    Calibrate microphone sensitivity by listening to ambient noise.
    Returns the RMS threshold for speech detection.
    """
    print("Calibrating noise... Please remain silent for", RECORD_SECONDS_CALIBRATION, "seconds.")

    p = pyaudio.PyAudio()
    stream = p.open(format=FORMAT,
                    channels=CHANNELS,
                    rate=RATE,
                    input=True,
                    frames_per_buffer=CHUNK)

    frames = []
    for i in range(0, int(RATE / CHUNK * RECORD_SECONDS_CALIBRATION)):
        data = stream.read(CHUNK)
        frames.append(data)

    stream.stop_stream()
    stream.close()
    p.terminate()

    # Calculate RMS of noise
    noise_data = b''.join(frames)
    rms = audioop.rms(noise_data, 2)  # 2 bytes per sample for paInt16
    threshold = rms * SILENCE_THRESHOLD_FACTOR
    print(f"Noise calibration complete. RMS: {rms}, Threshold: {threshold}")
    return threshold

def record_speech(threshold):
    """
    Record speech until silence or max time reached.
    Returns the filename of the recorded audio.
    """
    print("Listening for speech... Speak now.")

    p = pyaudio.PyAudio()
    stream = p.open(format=FORMAT,
                    channels=CHANNELS,
                    rate=RATE,
                    input=True,
                    frames_per_buffer=CHUNK)

    frames = []
    silent_chunks = 0
    started = False

    for i in range(0, int(RATE / CHUNK * RECORD_SECONDS_MAX)):
        data = stream.read(CHUNK)
        rms = audioop.rms(data, 2)

        if rms > threshold:
            if not started:
                print("Speech detected, recording...")
                started = True
            silent_chunks = 0
            frames.append(data)
        elif started:
            silent_chunks += 1
            frames.append(data)
            if silent_chunks > (SILENCE_DURATION * RATE / CHUNK):
                print("Silence detected, stopping recording.")
                break
        else:
            # Still waiting for speech
            pass

    stream.stop_stream()
    stream.close()
    p.terminate()

    if not frames:
        print("No speech detected.")
        return None

    # Save to file
    filename = "speech.wav"
    wf = wave.open(filename, 'wb')
    wf.setnchannels(CHANNELS)
    wf.setsampwidth(p.get_sample_size(FORMAT))
    wf.setframerate(RATE)
    wf.writeframes(b''.join(frames))
    wf.close()

    print(f"Speech recorded to {filename}")
    return filename

def recognize_speech(filename):
    """
    Convert speech audio to text using Google Speech Recognition.
    """
    recognizer = sr.Recognizer()
    with sr.AudioFile(filename) as source:
        audio = recognizer.record(source)

    try:
        text = recognizer.recognize_google(audio)
        print("Recognized text:", text)
        return text
    except sr.UnknownValueError:
        print("Could not understand audio")
        return None
    except sr.RequestError as e:
        print("Could not request results from Google Speech Recognition service; {0}".format(e))
        return None

def manual_noise_reduction():
    """
    Manual noise reduction workflow using Sox.
    This is an interactive function for more control.
    """
    print("Manual Noise Reduction with Sox")
    print("Step 1: Record 5 seconds of background noise")

    input("Press Enter to start recording noise.wav...")
    subprocess.run([ARECORD_PATH, '-f', 'S16_LE', '-r', str(RATE), '-c', str(CHANNELS), '-d', '5', 'noise.wav'])

    print("Step 2: Create noise profile")
    subprocess.run([SOX_PATH, 'noise.wav', '-n', 'noiseprof', 'noise.prof'])

    print("Step 3: Record actual speech")
    input("Press Enter to start recording speech.wav...")
    subprocess.run([ARECORD_PATH, '-f', 'S16_LE', '-r', str(RATE), '-c', str(CHANNELS), '-d', '10', 'speech.wav'])

    print("Step 4: Apply noise reduction")
    subprocess.run([SOX_PATH, 'speech.wav', 'cleaned.wav', 'noisered', 'noise.prof', '0.21'])

    print("Step 5: Playback cleaned audio")
    subprocess.run([APLAY_PATH, 'cleaned.wav'])

def main():
    print("Audio Noise Filter and Speech Recognition")
    print("========================================")

    # Check if Sox is installed for manual mode
    try:
        subprocess.run([SOX_PATH, '--version'], capture_output=True)
        sox_available = True
    except FileNotFoundError:
        sox_available = False
        print("Warning: Sox not found. Manual noise reduction will not be available.")

    choice = input("Choose mode: (A)utomatic or (M)anual noise reduction: ").lower()

    if choice == 'm' and sox_available:
        manual_noise_reduction()
    elif choice == 'a':
        # Automatic mode
        threshold = calibrate_noise()
        filename = record_speech(threshold)
        if filename:
            text = recognize_speech(filename)
            if text:
                print("Final recognized text:", text)
    else:
        print("Invalid choice or Sox not available.")

if __name__ == "__main__":
    main()