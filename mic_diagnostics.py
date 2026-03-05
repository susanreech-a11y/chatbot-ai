"""
Microphone diagnostics utility module.
Helps troubleshoot audio input issues and provides device information.
"""

import speech_recognition as sr
import sys


def print_section(title):
    """Print a formatted section header."""
    print(f"\n{'='*60}")
    print(f"{title}")
    print(f"{'='*60}")


def list_devices():
    """Display all available audio devices."""
    print_section("Available Microphones/Audio Devices")
    
    try:
        devices = sr.Microphone.list_microphone_names()
        if not devices:
            print("No microphones found!")
            return False
        
        for idx, device_name in enumerate(devices):
            marker = " [DEFAULT]" if idx == 0 else ""
            print(f"  [{idx}] {device_name}{marker}")
        return True
    
    except Exception as e:
        print(f"Error listing devices: {e}")
        return False


def check_microphone_access(device_index=0):
    """Check if we can access a specific microphone."""
    print_section("Microphone Access Test")
    
    try:
        devices = sr.Microphone.list_microphone_names()
        if device_index >= len(devices):
            print(f"Error: Device index {device_index} does not exist.")
            print(f"Valid indices: 0 to {len(devices) - 1}")
            return False
        
        device_name = devices[device_index]
        print(f"Testing device [{device_index}]: {device_name}")
        
        with sr.Microphone(device_index=device_index) as source:
            print("✓ Microphone hardware access: OK")
            print("✓ PyAudio device opened successfully")
            return True
    
    except Exception as e:
        print(f"✗ Cannot access microphone: {e}")
        return False


def test_audio_detection(device_index=0):
    """Test if microphone can detect sound/speech."""
    print_section("Audio Detection Test")
    
    recognizer = sr.Recognizer()
    
    try:
        with sr.Microphone(device_index=device_index) as source:
            print("Adjusting for ambient noise... (2 seconds)")
            recognizer.adjust_for_ambient_noise(source, duration=2)
            print("✓ Ambient noise adjustment: OK")
            
            print("\nListening for audio... (5 seconds)")
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=5)
            print("✓ Audio captured successfully")
            
            # Try to recognize
            try:
                text = recognizer.recognize_google(audio)
                print(f"✓ Speech recognized: '{text}'")
                return True
            except sr.UnknownValueError:
                print("⚠ Audio captured but not recognized as speech.")
                print("  Try speaking more clearly and loudly.")
                return False
            except sr.RequestError as e:
                print(f"⚠ Network error (Google Speech API): {e}")
                print("  Check your internet connection.")
                return False
    
    except sr.WaitTimeoutError:
        print("✗ No audio detected within 5 seconds.")
        print("  Check that:")
        print("  - Microphone is not muted")
        print("  - Microphone is connected")
        print("  - You are speaking clearly")
        return False
    
    except Exception as e:
        print(f"✗ Audio detection failed: {e}")
        return False


def full_diagnostic(device_index=0):
    """Run all diagnostics and return overall status."""
    print("\n" + "="*60)
    print("MICROPHONE DIAGNOSTIC SUITE")
    print("="*60)
    
    results = {}
    
    # Test 1: List devices
    results['list'] = list_devices()
    
    # Test 2: Microphone access
    results['access'] = check_microphone_access(device_index)
    
    # Test 3: Audio detection
    if results['access']:
        results['audio'] = test_audio_detection(device_index)
    else:
        results['audio'] = False
    
    # Summary
    print_section("Diagnostic Summary")
    
    all_passed = all(results.values())
    
    print(f"Device listing:     {'✓ PASS' if results['list'] else '✗ FAIL'}")
    print(f"Microphone access:  {'✓ PASS' if results['access'] else '✗ FAIL'}")
    print(f"Audio detection:    {'✓ PASS' if results['audio'] else '✗ FAIL'}")
    
    if all_passed:
        print("\n✓ All tests passed! Your microphone is ready to use.")
        return 0
    else:
        print("\n✗ Some tests failed. See details above for troubleshooting.")
        return 1


if __name__ == "__main__":
    device_idx = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    sys.exit(full_diagnostic(device_idx))
