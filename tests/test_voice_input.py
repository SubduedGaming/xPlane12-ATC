#!/usr/bin/env python3
"""
Voice Input System Test Script

This is a standalone test script for the voice input/output system.
It allows testing the complete voice pipeline WITHOUT X-Plane running.

Features:
- Test microphone input
- Test speech-to-text (Whisper)
- Test text-to-speech (pyttsx3)
- Test complete round-trip (record -> transcribe -> speak back)
- Keyboard controls (space to record, q to quit)

Usage:
    python tests/test_voice_input.py [--mode MODE]

Modes:
    full    - Full test (record, transcribe, speak back) [DEFAULT]
    input   - Test audio input only
    stt     - Test speech-to-text only
    tts     - Test text-to-speech only
    devices - List audio devices

Requirements:
    - Microphone connected
    - Space to record (hold space, release to stop)
    - Python keyboard module (pip install keyboard)

Author: XPlane ATC AI Project
"""

import sys
import os
import argparse
import time
import logging

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from voice.audio_input import AudioInput
from voice.speech_to_text import SpeechToText
from voice.text_to_speech import TextToSpeech
from config import Config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    datefmt='%H:%M:%S'
)
logger = logging.getLogger(__name__)


def print_header():
    """Print test script header."""
    print("=" * 70)
    print("  XPLANE ATC AI - VOICE SYSTEM TEST")
    print("=" * 70)
    print()


def print_controls():
    """Print keyboard controls."""
    print("CONTROLS:")
    print("  SPACE  - Hold to record, release to stop and transcribe")
    print("  Q      - Quit")
    print("  C      - Clear TTS queue")
    print()


def test_audio_devices():
    """List all available audio input devices."""
    print_header()
    print("Available Audio Input Devices:")
    print("-" * 70)

    try:
        config = Config()
        audio = AudioInput(config)
        devices = audio.list_audio_devices()

        if not devices:
            print("  No audio input devices found!")
            return

        for device in devices:
            print(f"  [{device['index']}] {device['name']}")
            print(f"       Channels: {device['channels']}, Sample Rate: {device['sample_rate']} Hz")
            print()

        print(f"Total devices: {len(devices)}")

    except Exception as e:
        logger.error(f"Failed to list devices: {e}")


def test_audio_input_only():
    """Test audio input (record and save to file)."""
    print_header()
    print("AUDIO INPUT TEST")
    print("-" * 70)
    print("This will record audio and save to 'test_recording.wav'")
    print()
    print_controls()

    try:
        # Initialize
        config = Config()
        audio = AudioInput(config)
        audio.start_listening()

        # Get keyboard module
        try:
            import keyboard
        except ImportError:
            print("ERROR: 'keyboard' module not found. Install with: pip install keyboard")
            return

        print("Ready to record...")
        print()

        while True:
            # Check for space key (start recording)
            if keyboard.is_pressed('space'):
                if not audio.is_recording():
                    audio.start_recording()
                    print("🔴 RECORDING... (release SPACE to stop)")
                    time.sleep(0.2)  # Debounce

                    # Wait for release
                    while keyboard.is_pressed('space'):
                        audio.read_audio_chunk()
                        time.sleep(0.01)

                    # Stop recording
                    audio_data = audio.stop_recording()
                    print("⏸️  Stopped")

                    # Save to file
                    filename = f"test_recording_{int(time.time())}.wav"
                    audio.save_recording(audio_data, filename)
                    print(f"✅ Saved to: {filename}")
                    print()

            # Check for quit
            if keyboard.is_pressed('q'):
                print("\nExiting...")
                break

            # Continue reading audio
            audio.read_audio_chunk()
            time.sleep(0.01)

    except KeyboardInterrupt:
        print("\nInterrupted")

    finally:
        audio.stop_listening()
        print("Test complete")


def test_stt_only():
    """Test speech-to-text from a file."""
    print_header()
    print("SPEECH-TO-TEXT TEST")
    print("-" * 70)

    # Look for existing WAV files
    test_files = [f for f in os.listdir('.') if f.startswith('test_recording') and f.endswith('.wav')]

    if not test_files:
        print("No test recording files found!")
        print("Run with --mode input first to create a recording.")
        return

    print("Available test recordings:")
    for i, f in enumerate(test_files, 1):
        print(f"  [{i}] {f}")
    print()

    try:
        choice = input("Enter file number to transcribe (or press Enter for most recent): ").strip()

        if choice:
            file_index = int(choice) - 1
            if 0 <= file_index < len(test_files):
                audio_file = test_files[file_index]
            else:
                print("Invalid choice")
                return
        else:
            # Use most recent
            test_files.sort(reverse=True)
            audio_file = test_files[0]

        print(f"\nTranscribing: {audio_file}")
        print("-" * 70)

        # Initialize STT
        config = Config()
        stt = SpeechToText(config)

        # Transcribe
        text = stt.transcribe_file(audio_file)

        print("\nRESULT:")
        print(f"  '{text}'")
        print()

    except Exception as e:
        logger.error(f"Error: {e}")


def test_tts_only():
    """Test text-to-speech."""
    print_header()
    print("TEXT-TO-SPEECH TEST")
    print("-" * 70)
    print()

    try:
        config = Config()
        tts = TextToSpeech(config)
        tts.start()

        # Test messages
        messages = [
            "November one two three four five, cleared to land runway two seven right",
            "Delta seven twenty three, taxi via alpha, bravo to runway three three left",
            "United five eighteen, contact departure on one two four point niner five",
            "American four sixty two, descend and maintain flight level two four zero",
            "Southwest one eighty five, turn left heading two seven zero, vectors for final approach",
        ]

        print("Available test messages:")
        for i, msg in enumerate(messages, 1):
            print(f"  [{i}] {msg}")
        print(f"  [{len(messages) + 1}] Custom message")
        print()

        while True:
            choice = input("Select message number (or Q to quit): ").strip().upper()

            if choice == 'Q':
                break

            try:
                choice_num = int(choice)

                if 1 <= choice_num <= len(messages):
                    message = messages[choice_num - 1]
                    print(f"\nSpeaking: {message}")
                    tts.speak(message, blocking=True)
                    print("Done\n")

                elif choice_num == len(messages) + 1:
                    custom = input("Enter custom message: ").strip()
                    if custom:
                        print(f"\nSpeaking: {custom}")
                        tts.speak(custom, blocking=True)
                        print("Done\n")

                else:
                    print("Invalid choice")

            except ValueError:
                print("Invalid input")

        tts.stop()

    except Exception as e:
        logger.error(f"Error: {e}")


def test_full_voice_system():
    """Test complete voice system (record -> transcribe -> speak back)."""
    print_header()
    print("FULL VOICE SYSTEM TEST")
    print("-" * 70)
    print("This tests the complete pipeline:")
    print("  1. Record audio from microphone (hold SPACE)")
    print("  2. Transcribe using Whisper")
    print("  3. Speak back transcription using TTS")
    print()
    print_controls()

    try:
        # Get keyboard module
        try:
            import keyboard
        except ImportError:
            print("ERROR: 'keyboard' module not found. Install with: pip install keyboard")
            return

        # Initialize all components
        print("Initializing components...")
        config = Config()

        audio = AudioInput(config)
        stt = SpeechToText(config)
        tts = TextToSpeech(config)

        # Start services
        audio.start_listening()
        tts.start()

        # Print audio info
        info = audio.get_audio_info()
        print(f"\nAudio Configuration:")
        print(f"  Sample Rate: {info['sample_rate']} Hz")
        print(f"  Channels: {info['channels']} (mono)")
        print(f"  Format: {info['format']}")
        print(f"  Max Recording: ~{info['buffer_max_duration_sec']:.1f} seconds")
        print()

        print("Ready! Try saying an ATC command like:")
        print("  'Request taxi to runway two seven right'")
        print("  'Cleared for takeoff runway three three left'")
        print("  'Contact tower on one one eight point one'")
        print()

        recording_count = 0

        while True:
            # Check for space key (start recording)
            if keyboard.is_pressed('space'):
                if not audio.is_recording():
                    recording_count += 1
                    audio.start_recording()
                    print(f"\n[Recording #{recording_count}]")
                    print("🔴 RECORDING... (speak now, release SPACE when done)")
                    time.sleep(0.2)  # Debounce

                    # Wait for release
                    while keyboard.is_pressed('space'):
                        audio.read_audio_chunk()
                        time.sleep(0.01)

                    # Stop recording
                    audio_data = audio.stop_recording()
                    print("⏸️  Processing...")

                    # Save for debugging
                    debug_filename = f"debug_recording_{recording_count}.wav"
                    audio.save_recording(audio_data, debug_filename)
                    logger.debug(f"Saved debug recording: {debug_filename}")

                    # Transcribe
                    text = stt.transcribe(audio_data)

                    if text:
                        print(f"✅ Transcribed: '{text}'")
                        print(f"🔊 Speaking back...")

                        # Speak back the transcription
                        tts.speak(f"You said: {text}", blocking=True)
                        print("Done\n")
                    else:
                        print("❌ No speech detected or transcription failed\n")

            # Check for clear queue
            if keyboard.is_pressed('c'):
                tts.clear_queue()
                print("🗑️  TTS queue cleared")
                time.sleep(0.3)  # Debounce

            # Check for quit
            if keyboard.is_pressed('q'):
                print("\nExiting...")
                break

            # Continue reading audio
            audio.read_audio_chunk()
            time.sleep(0.01)

    except KeyboardInterrupt:
        print("\nInterrupted")

    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)

    finally:
        print("\nCleaning up...")
        audio.stop_listening()
        tts.stop()
        print(f"Completed {recording_count} recordings")
        print("Test complete")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='Test XPlane ATC AI voice system',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python tests/test_voice_input.py                  # Full test (default)
  python tests/test_voice_input.py --mode full      # Full test
  python tests/test_voice_input.py --mode input     # Audio input only
  python tests/test_voice_input.py --mode stt       # Speech-to-text only
  python tests/test_voice_input.py --mode tts       # Text-to-speech only
  python tests/test_voice_input.py --mode devices   # List audio devices
        """
    )

    parser.add_argument(
        '--mode',
        choices=['full', 'input', 'stt', 'tts', 'devices'],
        default='full',
        help='Test mode (default: full)'
    )

    args = parser.parse_args()

    # Run selected test mode
    try:
        if args.mode == 'devices':
            test_audio_devices()
        elif args.mode == 'input':
            test_audio_input_only()
        elif args.mode == 'stt':
            test_stt_only()
        elif args.mode == 'tts':
            test_tts_only()
        else:  # full
            test_full_voice_system()

    except Exception as e:
        logger.error(f"Test failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
