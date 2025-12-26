# Voice System Setup Guide

This guide will help you set up and test the complete voice input/output system for XPlane ATC AI.

## Overview

The voice system consists of three main components:

1. **AudioInput** (`src/voice/audio_input.py`) - Microphone input with push-to-talk
2. **SpeechToText** (`src/voice/speech_to_text.py`) - OpenAI Whisper for transcription
3. **TextToSpeech** (`src/voice/text_to_speech.py`) - pyttsx3 for voice output

## Installation

### 1. Install System Dependencies

**Linux (Ubuntu/Debian):**
```bash
# Install PortAudio (required for PyAudio)
sudo apt-get update
sudo apt-get install -y portaudio19-dev python3-pyaudio

# Install espeak (required for pyttsx3)
sudo apt-get install -y espeak espeak-data

# Install FFmpeg (required for Whisper)
sudo apt-get install -y ffmpeg
```

**macOS:**
```bash
# Install PortAudio
brew install portaudio

# Install FFmpeg
brew install ffmpeg
```

**Windows:**
```bash
# Install FFmpeg
# Download from: https://ffmpeg.org/download.html
# Add to PATH

# PyAudio will be installed via pipwin
```

### 2. Install Python Dependencies

```bash
# Activate your virtual environment first
source xplane_atc_env/bin/activate  # Linux/macOS
# or
xplane_atc_env\Scripts\activate     # Windows

# Install voice system dependencies
pip install pyaudio
pip install openai-whisper
pip install pyttsx3
pip install keyboard  # For testing

# If PyAudio installation fails on Windows:
pip install pipwin
pipwin install pyaudio
```

### 3. Verify Installation

Run this command to check all dependencies are installed:

```bash
python -c "import pyaudio; import whisper; import pyttsx3; print('✓ All dependencies installed')"
```

If you see "✓ All dependencies installed", you're ready to go!

## Configuration

Edit `data/config.yaml` and ensure these settings are present:

```yaml
voice:
  # Push-to-talk key (for X-Plane integration)
  push_to_talk_key: "V"

  # Audio input device (null = default microphone)
  input_device: null

  # Whisper model: tiny, base, small, medium, large
  # Start with 'base' for good balance
  stt_model: "base"

  # TTS settings
  tts_engine: "pyttsx3"
  tts_rate: 150      # Words per minute (100-200 typical)
  tts_volume: 0.9    # 0.0 to 1.0
```

## Testing

### Step 1: List Audio Devices

First, check which audio input devices are available:

```bash
python tests/test_voice_input.py --mode devices
```

This will show all available microphones. If your preferred microphone isn't the default, note its index number and set it in `config.yaml`:

```yaml
voice:
  input_device: 2  # Use your device index
```

### Step 2: Test Microphone Input

Test that your microphone is working and can record audio:

```bash
python tests/test_voice_input.py --mode input
```

**Controls:**
- Press and hold **SPACE** to record
- Release **SPACE** to stop
- Press **Q** to quit

This will save recordings as `test_recording_*.wav` files.

### Step 3: Test Speech-to-Text

Test that Whisper can transcribe your recordings:

```bash
python tests/test_voice_input.py --mode stt
```

This will transcribe the recordings you created in Step 2.

**Note:** The first run will download the Whisper model (~140MB for 'base' model) to `~/.cache/whisper`. This only happens once.

### Step 4: Test Text-to-Speech

Test that TTS is working:

```bash
python tests/test_voice_input.py --mode tts
```

You should hear ATC messages spoken through your speakers.

### Step 5: Full System Test

Test the complete pipeline (record → transcribe → speak back):

```bash
python tests/test_voice_input.py
# or
python tests/test_voice_input.py --mode full
```

**How to use:**
1. Press and hold **SPACE**
2. Speak an ATC command (e.g., "Request taxi to runway two seven right")
3. Release **SPACE**
4. Wait for transcription
5. Hear the system speak back what you said

**Controls:**
- **SPACE** - Hold to record, release to stop
- **C** - Clear TTS queue
- **Q** - Quit

## Example ATC Commands to Try

Try speaking these realistic ATC commands:

**Pilot Requests:**
- "Request taxi to runway two seven right"
- "Ready for departure"
- "Request landing clearance"
- "Request frequency change"

**ATC Responses:**
- "Cleared for takeoff runway two seven right"
- "Taxi via alpha bravo to runway three three left"
- "Contact tower on one one eight point one"
- "Descend and maintain flight level two four zero"

## Troubleshooting

### Issue: No audio devices found

**Solution:**
1. Check microphone is connected and enabled in system settings
2. Run `python tests/test_voice_input.py --mode devices`
3. Try specifying a device index in config.yaml

### Issue: PyAudio import error

**Linux:**
```bash
sudo apt-get install portaudio19-dev python3-dev
pip install --upgrade pyaudio
```

**Windows:**
```bash
pip install pipwin
pipwin install pyaudio
```

### Issue: Whisper model download fails

**Solution:**
1. Check internet connection
2. Ensure you have ~500MB free disk space in `~/.cache/whisper`
3. Try manually downloading from: https://github.com/openai/whisper
4. Use a smaller model: change `stt_model: "tiny"` in config.yaml

### Issue: Poor transcription accuracy

**Solutions:**
1. Use a larger Whisper model (`small`, `medium`, or `large`)
2. Speak more clearly and reduce background noise
3. Use a better quality microphone
4. Ensure 16kHz recording (already configured)

### Issue: TTS not working or no sound

**Linux:**
```bash
# Install espeak
sudo apt-get install espeak espeak-data

# Test espeak directly
espeak "test"
```

**Check system audio:**
```bash
# Linux
aplay /usr/share/sounds/alsa/Front_Center.wav

# macOS
say "test"
```

### Issue: "keyboard module not found"

```bash
pip install keyboard
```

**Note:** On Linux, you may need to run with sudo for keyboard module to work:
```bash
sudo python tests/test_voice_input.py
```

Or use an alternative without keyboard module (see `src/voice/example_usage.py`).

## Performance Tips

### Whisper Model Selection

| Model  | Size  | Speed    | Accuracy | Recommended Use |
|--------|-------|----------|----------|-----------------|
| tiny   | 39M   | Fastest  | Lowest   | Quick testing   |
| base   | 74M   | Fast     | Good     | **Recommended** |
| small  | 244M  | Medium   | Better   | Higher accuracy |
| medium | 769M  | Slow     | High     | Best accuracy   |
| large  | 1550M | Slowest  | Best     | Production      |

**Recommendation:** Start with `base`. Upgrade to `small` or `medium` if accuracy is insufficient.

### TTS Configuration

- **Speed:** Adjust `tts_rate` (100-200 wpm). ATC typically uses 150-170 wpm.
- **Voice:** The system auto-selects a male voice when available (more realistic for ATC).
- **Volume:** Adjust `tts_volume` (0.0-1.0) if too quiet/loud.

## Next Steps

Once the voice system is working:

1. **Integrate with X-Plane:** The plugin will use these components for real ATC interaction
2. **Train with ATC phraseology:** Practice standard ATC commands
3. **Customize vocabulary:** Add your aircraft callsign and frequent airports

## Example Usage in Code

See `src/voice/example_usage.py` for code examples:

```bash
python src/voice/example_usage.py
```

This demonstrates:
- Basic recording
- Speech-to-text transcription
- Text-to-speech output
- Complete voice pipeline
- Error handling

## Additional Resources

- **OpenAI Whisper:** https://github.com/openai/whisper
- **PyAudio Documentation:** https://people.csail.mit.edu/hubert/pyaudio/
- **pyttsx3 Documentation:** https://pyttsx3.readthedocs.io/
- **ATC Phraseology Guide:** https://www.faa.gov/air_traffic/publications/

## Support

If you encounter issues:

1. Check the logs in `logs/xplane_atc.log`
2. Run tests individually to isolate the problem
3. Verify all dependencies are installed
4. Check microphone/speaker hardware is working

## File Structure

```
src/voice/
├── __init__.py              # Package initialization
├── audio_input.py           # Microphone input with push-to-talk
├── speech_to_text.py        # Whisper speech recognition
├── text_to_speech.py        # TTS voice output
├── example_usage.py         # Code examples
└── README.md                # Component documentation

tests/
└── test_voice_input.py      # Standalone test script
```

## Success Criteria

You'll know the voice system is ready when:

1. ✓ All tests pass without errors
2. ✓ You can record audio and save to WAV
3. ✓ Whisper transcribes your speech accurately
4. ✓ TTS speaks back clearly
5. ✓ Full pipeline works (record → transcribe → respond)

Once all tests pass, you're ready to integrate with X-Plane!
