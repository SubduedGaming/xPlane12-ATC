#!/usr/bin/env python3
"""
Voice System Example Usage

This file demonstrates how to use the voice input/output components
in your own code. These are simplified examples for educational purposes.

Author: XPlane ATC AI Project
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from voice.audio_input import AudioInput
from voice.speech_to_text import SpeechToText
from voice.text_to_speech import TextToSpeech
from config import Config
import time


def example_1_basic_recording():
    """
    Example 1: Basic audio recording

    Shows how to record audio and save it to a file.
    """
    print("Example 1: Basic Audio Recording")
    print("-" * 50)

    config = Config()
    audio = AudioInput(config)

    # Start listening
    audio.start_listening()

    print("Press Enter to start recording...")
    input()

    # Record for 3 seconds
    audio.start_recording()
    print("Recording for 3 seconds...")

    start_time = time.time()
    while time.time() - start_time < 3.0:
        audio.read_audio_chunk()
        time.sleep(0.01)

    # Stop and save
    audio_data = audio.stop_recording()
    audio.save_recording(audio_data, "example_recording.wav")
    print("Saved to example_recording.wav")

    # Clean up
    audio.stop_listening()
    print()


def example_2_speech_to_text():
    """
    Example 2: Speech-to-text transcription

    Shows how to transcribe recorded audio.
    """
    print("Example 2: Speech-to-Text")
    print("-" * 50)

    config = Config()
    stt = SpeechToText(config)

    # Transcribe the file we created in example 1
    if os.path.exists("example_recording.wav"):
        text = stt.transcribe_file("example_recording.wav")
        print(f"Transcribed text: '{text}'")
    else:
        print("No recording found. Run example 1 first.")

    print()


def example_3_text_to_speech():
    """
    Example 3: Text-to-speech

    Shows how to use TTS to speak text.
    """
    print("Example 3: Text-to-Speech")
    print("-" * 50)

    config = Config()
    tts = TextToSpeech(config)
    tts.start()

    # Speak a message (blocking)
    message = "November one two three four five, cleared to land runway two seven right"
    print(f"Speaking: '{message}'")
    tts.speak(message, blocking=True)

    # Speak multiple messages asynchronously
    print("\nQueuing multiple messages...")
    tts.speak("Contact tower on one one eight point one")
    tts.speak("Taxi via alpha to runway three three left")
    tts.speak("Hold short of runway two seven right")

    print(f"Queue size: {tts.get_queue_size()} messages")

    # Wait for all to complete
    tts.wait_until_done()
    print("All messages spoken")

    tts.stop()
    print()


def example_4_complete_pipeline():
    """
    Example 4: Complete voice pipeline

    Shows the full workflow: record -> transcribe -> process -> respond
    """
    print("Example 4: Complete Pipeline")
    print("-" * 50)

    config = Config()
    audio = AudioInput(config)
    stt = SpeechToText(config)
    tts = TextToSpeech(config)

    # Start services
    audio.start_listening()
    tts.start()

    print("Speak a command when ready...")
    input("Press Enter to start recording (3 seconds)...")

    # Record
    audio.start_recording()
    print("Recording...")
    start_time = time.time()
    while time.time() - start_time < 3.0:
        audio.read_audio_chunk()
        time.sleep(0.01)

    audio_data = audio.stop_recording()
    print("Processing...")

    # Transcribe
    pilot_command = stt.transcribe(audio_data)
    print(f"Pilot said: '{pilot_command}'")

    # Simple response logic (in real system, this would be ATC logic)
    if "taxi" in pilot_command.lower():
        response = "Taxi approved, runway two seven right via alpha, bravo"
    elif "takeoff" in pilot_command.lower() or "take off" in pilot_command.lower():
        response = "Cleared for takeoff, runway two seven right"
    elif "land" in pilot_command.lower():
        response = "Cleared to land, runway two seven right, wind two seven zero at eight"
    else:
        response = "Say again your last transmission"

    # Speak response
    print(f"ATC response: '{response}'")
    tts.speak(response, blocking=True)

    # Clean up
    audio.stop_listening()
    tts.stop()
    print("Done!")
    print()


def example_5_custom_vocabulary():
    """
    Example 5: Adding custom vocabulary

    Shows how to add custom terms to improve recognition.
    """
    print("Example 5: Custom Vocabulary")
    print("-" * 50)

    config = Config()
    stt = SpeechToText(config)

    # Add custom aircraft callsigns
    custom_terms = [
        "november one two three four five",
        "delta seven twenty three",
        "united five eighteen",
        "southwest one eighty five",
    ]

    stt.add_custom_vocabulary(custom_terms)
    print(f"Added {len(custom_terms)} custom terms")
    print("Custom terms will improve recognition of these callsigns")
    print()


def example_6_audio_device_selection():
    """
    Example 6: Audio device enumeration

    Shows how to list and select audio input devices.
    """
    print("Example 6: Audio Device Selection")
    print("-" * 50)

    config = Config()
    audio = AudioInput(config)

    # List devices
    devices = audio.list_audio_devices()

    print("Available audio input devices:")
    for device in devices:
        print(f"  [{device['index']}] {device['name']}")
        print(f"       Channels: {device['channels']}, Sample Rate: {device['sample_rate']} Hz")

    print("\nTo use a specific device, set in config.yaml:")
    print("voice:")
    print("  input_device: <index>")
    print()


def example_7_error_handling():
    """
    Example 7: Error handling

    Shows proper error handling for voice components.
    """
    print("Example 7: Error Handling")
    print("-" * 50)

    try:
        config = Config()

        # Initialize components with error handling
        try:
            audio = AudioInput(config)
            audio.start_listening()
            print("Audio input: OK")
        except Exception as e:
            print(f"Audio input error: {e}")
            return

        try:
            stt = SpeechToText(config)
            print("Speech-to-text: OK")
        except Exception as e:
            print(f"STT error: {e}")
            audio.stop_listening()
            return

        try:
            tts = TextToSpeech(config)
            tts.start()
            print("Text-to-speech: OK")
        except Exception as e:
            print(f"TTS error: {e}")
            audio.stop_listening()
            return

        # Test transcription with error handling
        print("\nTesting transcription...")
        try:
            # Try to transcribe empty data
            result = stt.transcribe(b'')
            print(f"Empty transcription result: '{result}'")
        except Exception as e:
            print(f"Transcription error (expected): {e}")

        # Clean up
        audio.stop_listening()
        tts.stop()

        print("\nAll components working correctly!")

    except Exception as e:
        print(f"Unexpected error: {e}")

    print()


def main():
    """Run all examples."""
    print("=" * 70)
    print("  VOICE SYSTEM EXAMPLE USAGE")
    print("=" * 70)
    print()

    examples = [
        ("Basic Recording", example_1_basic_recording),
        ("Speech-to-Text", example_2_speech_to_text),
        ("Text-to-Speech", example_3_text_to_speech),
        ("Complete Pipeline", example_4_complete_pipeline),
        ("Custom Vocabulary", example_5_custom_vocabulary),
        ("Audio Devices", example_6_audio_device_selection),
        ("Error Handling", example_7_error_handling),
    ]

    print("Available examples:")
    for i, (name, _) in enumerate(examples, 1):
        print(f"  {i}. {name}")
    print(f"  {len(examples) + 1}. Run all examples")
    print()

    try:
        choice = input("Select example (1-{}): ".format(len(examples) + 1)).strip()
        choice = int(choice)

        if 1 <= choice <= len(examples):
            # Run single example
            name, func = examples[choice - 1]
            print()
            func()
        elif choice == len(examples) + 1:
            # Run all examples
            for name, func in examples:
                func()
                input("Press Enter to continue to next example...")
                print()
        else:
            print("Invalid choice")

    except ValueError:
        print("Invalid input")
    except KeyboardInterrupt:
        print("\nCancelled")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    main()
