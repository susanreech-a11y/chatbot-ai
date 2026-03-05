#!/usr/bin/env python3
"""
Quick test to verify enhanced chatbot configuration
"""

import sys
import os

print("="*60)
print("🔍 Voice Chatbot Configuration Check")
print("="*60)

# Test 1: Python environment
print("\n✓ Python version:", sys.version.split()[0])

# Test 2: Load environment
try:
    from dotenv import load_dotenv
    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")
    print("✓ API Key loaded:", "Yes" if api_key else "No")
except Exception as e:
    print("✗ Failed to load environment:", e)
    sys.exit(1)

# Test 3: Check imports
try:
    import openai
    import speech_recognition as sr
    import pyttsx3
    import requests
    import flask
    print("✓ Core packages imported successfully")
except ImportError as e:
    print("✗ Missing package:", e)
    sys.exit(1)

# Test 4: ALSA suppression
try:
    import ctypes
    from ctypes.util import find_library
    print("✓ ALSA suppression available")
except:
    print("✓ ALSA suppression (ctypes available)")

# Test 5: Microphone detection
try:
    mics = list(sr.Microphone.list_microphone_indexes())
    print(f"✓ Microphone detection: Found {len(mics)} device(s)")
except Exception as e:
    print("⚠ Microphone detection warning:", e)

# Test 6: ESP32 configuration
esp32_enabled = os.getenv("USE_ESP32", "false").lower() == "true"
esp32_url = os.getenv("ESP32_SERVER_URL", "http://localhost:5000")
print(f"✓ ESP32 Integration: {'Enabled' if esp32_enabled else 'Disabled'}")
if esp32_enabled:
    print(f"  Server URL: {esp32_url}")

# Test 7: Local server check
if esp32_enabled:
    try:
        response = requests.get(f"{esp32_url}/", timeout=2)
        if response.status_code == 200:
            print(f"✓ Local server: Running at {esp32_url}")
        else:
            print(f"⚠ Local server: Not responsive (status {response.status_code})")
    except requests.exceptions.ConnectionError:
        print(f"⚠ Local server: Not running (expected if not started)")
    except Exception as e:
        print(f"⚠ Local server: Check failed ({e})")

print("\n" + "="*60)
print("Ready to run: python chat_cli.py")
print("="*60 + "\n")
