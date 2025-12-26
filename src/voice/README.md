# Voice Input/Output System

This directory contains the complete voice input and output system for the XPlane ATC AI project.

## Components

### 1. `audio_input.py` - AudioInput Class
Handles microphone input with push-to-talk functionality.

**Features:**
- 16kHz mono recording (optimized for Whisper)
- Real-time audio buffering
- Push-to-talk recording mode
- WAV file export for debugging
- Audio device enumeration

**Usage:**
```python
from voice.audio_input import AudioInput
from config import Config

config = Config()
audio = AudioInput(config)

# Start listening
audio.start_listening()

# Start recording (push-to-talk pressed)
audio.start_recording()

# Read audio continuously
while recording:
    audio.read_audio_chunk()

# Stop recording (push-to-talk released)
audio_data = audio.stop_recording()

# Save for debugging
audio.save_recording(audio_data, "recording.wav")

# Clean up
audio.stop_listening()
```

### 2. `speech_to_text.py` - SpeechToText Class
Converts speech to text using OpenAI Whisper.

**Features:**
- Multiple Whisper model sizes (tiny, base, small, medium, large)
- Aviation vocabulary hints for improved accuracy
- Support for both raw audio and file transcription
- Optimized for ATC phraseology

**Usage:**
```python
from voice.speech_to_text import SpeechToText
from config import Config

config = Config()
stt = SpeechToText(config)

# Transcribe raw audio
text = stt.transcribe(audio_data)
print(f"Transcribed: {text}")

# Or transcribe from file
text = stt.transcribe_file("recording.wav")
```

**Whisper Models:**
- `tiny` - Fastest, lowest accuracy (~39M params)
- `base` - Good balance for real-time (~74M params) **[DEFAULT]**
- `small` - Better accuracy, slower (~244M params)
- `medium` - High accuracy (~769M params)
- `large` - Best accuracy, slowest (~1550M params)

### 3. `text_to_speech.py` - TextToSpeech Class
Converts text to speech using pyttsx3.

**Features:**
- Async speech queuing (non-blocking)
- Configurable voice rate and volume
- Male/female voice selection
- Thread-safe queue management
- Queue control (clear, wait, etc.)

**Usage:**
```python
from voice.text_to_speech import TextToSpeech
from config import Config

config = Config()
tts = TextToSpeech(config)

# Start TTS worker
tts.start()

# Speak asynchronously (non-blocking)
tts.speak("November one two three, cleared for takeoff")

# Or speak synchronously (blocking)
tts.speak("Contact tower on one one eight point one", blocking=True)

# Wait for all speech to complete
tts.wait_until_done()

# Clean up
tts.stop()
```

## Configuration

Add these settings to your `data/config.yaml`:

```yaml
voice:
  # Push-to-talk key (for X-Plane integration)
  push_to_talk_key: "V"

  # Audio input device (null = default microphone)
  input_device: null

  # Whisper model: tiny, base, small, medium, large
  stt_model: "base"

  # TTS settings
  tts_engine: "pyttsx3"
  tts_rate: 150      # Words per minute
  tts_volume: 0.9    # 0.0 to 1.0
```

## Testing

Use the provided test script to verify the voice system:

```bash
# Full system test (record -> transcribe -> speak back)
python tests/test_voice_input.py

# Or test individual components:
python tests/test_voice_input.py --mode devices  # List audio devices
python tests/test_voice_input.py --mode input    # Test microphone only
python tests/test_voice_input.py --mode stt      # Test speech-to-text only
python tests/test_voice_input.py --mode tts      # Test text-to-speech only
```

### Test Controls:
- **SPACE** - Hold to record, release to stop and transcribe
- **Q** - Quit
- **C** - Clear TTS queue

## Dependencies

Install required packages:

```bash
pip install pyaudio openai-whisper pyttsx3
```

### Platform-Specific Notes:

**Linux:**
```bash
# Install PortAudio (required for PyAudio)
sudo apt-get install portaudio19-dev python3-pyaudio

# Install espeak (required for pyttsx3)
sudo apt-get install espeak
```

**macOS:**
```bash
brew install portaudio
pip install pyaudio
```

**Windows:**
```bash
pip install pipwin
pipwin install pyaudio
```

## Aviation Vocabulary

The speech-to-text system includes hints for aviation terminology:

**Commands:** cleared, taxi, takeoff, landing, approach, departure, hold short, etc.

**Phonetic Alphabet:** alpha, bravo, charlie, delta, echo, foxtrot, golf, hotel, etc.

**Numbers:** zero, one, two, three, niner, thousand, flight level, etc.

**Radio:** contact, tower, ground, center, frequency, squawk, transponder, etc.

**Acknowledgments:** wilco, roger, affirmative, negative, say again, read back, etc.

## Performance Tips

1. **Whisper Model Selection:**
   - Start with `base` for good balance
   - Use `tiny` for fastest performance (lower accuracy)
   - Use `small` or higher for better accuracy (slower)

2. **Audio Quality:**
   - Use a good quality microphone
   - Minimize background noise
   - Speak clearly and at moderate pace
   - Typical ATC cadence works best

3. **TTS Performance:**
   - Adjust `tts_rate` for faster/slower speech (100-200 wpm typical)
   - Use async mode for non-blocking speech
   - Clear queue if needed to interrupt long messages

## Troubleshooting

**No audio devices found:**
- Check microphone is connected and enabled
- Run `python tests/test_voice_input.py --mode devices` to list devices
- Set `voice.input_device` in config.yaml to specific device index

**Whisper model download fails:**
- Models are downloaded on first use to `~/.cache/whisper`
- Ensure internet connection for first run
- Try manually downloading from Whisper GitHub releases

**TTS no sound:**
- Check system audio output is working
- Verify TTS engine initialized (check logs)
- Try different voice in system settings

**Poor transcription accuracy:**
- Use larger Whisper model (e.g., `small` or `medium`)
- Speak more clearly and reduce background noise
- Add custom vocabulary with `stt.add_custom_vocabulary()`

## Integration with X-Plane

The voice system is designed to integrate with X-Plane via the plugin. See the main plugin documentation for integration details.

Basic integration flow:
1. Plugin monitors push-to-talk key
2. AudioInput records while key is held
3. SpeechToText transcribes on key release
4. ATC logic processes command
5. TextToSpeech speaks response

## License

Part of the XPlane ATC AI project.
