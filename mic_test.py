#!/usr/bin/env python3
"""
Robust microphone test script.
Detects available microphones, selects the default one, and tests speech-to-text.
Handles errors gracefully and provides clear feedback.
"""

import sys
import speech_recognition as sr

def list_microphones():
    """List all available microphone devices."""
    print("\n" + "="*60)
    print("Available Microphones:")
    print("="*60)
    
    try:
        for i, mic_name in enumerate(sr.Microphone.list_microphone_names()):
            print(f"  [{i}] {mic_name}")
        print("="*60 + "\n")
        return True
    except Exception as e:
        print(f"Error listing microphones: {e}\n")
        return False


def test_microphone_access(device_index=None):
    """Test if we can access the microphone hardware."""
    print("Testing microphone access...")
    
    try:
        with sr.Microphone(device_index=device_index) as source:
            print("✓ Microphone access: OK")
            return True
    except Exception as e:
        print(f"✗ Microphone access failed: {e}")
        return False


def capture_and_recognize(device_index=None, retries=2):
    """Capture audio and perform speech recognition with retries."""
    
    recognizer = sr.Recognizer()
    attempt = 0
    
    while attempt < retries:
        attempt += 1
        print(f"\n[Attempt {attempt}/{retries}]")
        print("Listening... speak clearly and naturally into your microphone.")
        print("(Waiting for speech, up to 10 seconds...)")
        
        try:
            with sr.Microphone(device_index=device_index) as source:
                # Adjust for ambient noise (helps with recognition)
                recognizer.adjust_for_ambient_noise(source, duration=0.5)
                
                # Listen with reasonable timeouts
                audio = recognizer.listen(
                    source,
                    timeout=10,           # wait up to 10 seconds for speech to start
                    phrase_time_limit=15  # limit single utterance to 15 seconds
                )
            
            print("\nProcessing audio... (sending to Google Speech Recognition)")
            
            # Try Google Speech Recognition (requires internet)
            try:
                text = recognizer.recognize_google(audio)
                print(f"\n✓ Successfully recognized:")
                print(f"  '{text}'")
                return True
                
            except sr.UnknownValueError:
                print("✗ Could not understand audio.")
                print("  Make sure you spoke clearly and loudly enough.")
                if attempt < retries:
                    print("  Try again...\n")
                continue
                
            except sr.RequestError as e:
                print(f"✗ Speech Recognition service error: {e}")
                print("  This usually means:")
                print("  - No internet connection")
                print("  - Google API is unavailable")
                print("  - Network timeout")
                return False
        
        except sr.WaitTimeoutError:
            print("✗ No speech detected within 10 seconds.")
            print("  Make sure:")
            print("  - Microphone is not muted")
            print("  - You are speaking clearly and audibly")
            if attempt < retries:
                print("  Try again...\n")
            continue
        
        except Exception as e:
            print(f"✗ Microphone error: {e}")
            print("  This could indicate:")
            print("  - Microphone is not connected")
            print("  - Microphone permissions issue")
            print("  - Audio driver problem")
            return False
    
    print(f"\n✗ Failed after {retries} attempts.")
    return False


def main():
    """Main test routine."""
    print("\n" + "="*60)
    print("MICROPHONE TEST SCRIPT")
    print("="*60)
    
    # Step 1: List available microphones
    if not list_microphones():
        print("Warning: Could not list microphones.")
    
    # Step 2: Test microphone access
    print("Step 1: Testing microphone hardware access...")
    if not test_microphone_access(device_index=0):
        print("\nTroubleshooting:")
        print("  - Check that your microphone is plugged in")
        print("  - Check that no other application is using the microphone")
        print("  - Try a different USB port or microphone")
        print("  - Check ALSA/audio device settings in your OS")
        return 1
    
    # Step 3: Test speech recognition
    print("\nStep 2: Testing speech recognition...")
    if not capture_and_recognize(device_index=0, retries=2):
        print("\nTroubleshooting:")
        print("  - Ensure you have an active internet connection")
        print("  - Speak clearly and at normal volume")
        print("  - Make sure background noise is minimal")
        print("  - Try saying 'hello' or 'test'")
        return 1
    
    print("\n" + "="*60)
    print("✓ ALL TESTS PASSED - Microphone is working!")
    print("="*60)
    print("\nYour microphone is ready for use in the chatbot.")
    print("Run: python chat_cli.py\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

