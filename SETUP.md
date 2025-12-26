# Complete Setup Guide - X-Plane 12 AI ATC

This guide will walk you through setting up the X-Plane 12 AI ATC system from scratch on your Linux system.

## System Information

**Your System**: RTX 5070 Ti 16GB, 64GB RAM, Ryzen 9 9950X
**OS**: Linux
**X-Plane Path**: `/home/george/.steam/steam/steamapps/common/X-Plane 12`
**Recommended LLM**: Local (Ollama with Llama 3.1 8B)

---

## Prerequisites

### Required Software
- [x] X-Plane 12 (installing via Steam)
- [ ] Python 3.10 or 3.11 (check with `python3 --version`)
- [ ] Git (check with `git --version`)
- [ ] Basic command line knowledge

### Hardware Requirements
- ✅ **Your system exceeds all requirements!**
- Minimum: 8GB RAM, 4-core CPU
- Recommended: 16GB RAM, 8-core CPU
- Microphone for voice input
- Speakers/headphones for TTS output

---

## Installation Steps

### 1. Install System Dependencies (5 minutes)

```bash
# Update package lists
sudo apt-get update

# Install audio and speech dependencies
sudo apt-get install -y \
    portaudio19-dev \
    python3-pyaudio \
    python3-dev \
    espeak \
    espeak-ng \
    ffmpeg \
    build-essential \
    libportaudio2
```

**Verify installation:**
```bash
# Test espeak (should speak "test")
espeak "test"

# Check portaudio
ls /usr/lib/x86_64-linux-gnu/libportaudio* 2>/dev/null && echo "PortAudio installed" || echo "PortAudio missing"
```

### 2. Set Up Python Environment (10 minutes)

```bash
# Navigate to project directory
cd /home/george/Documents/Python/inProgress/xPlane12-ATC

# Check Python version (should be 3.10 or 3.11)
python3 --version

# Create virtual environment
python3 -m venv xplane_atc_env

# Activate virtual environment
source xplane_atc_env/bin/activate

# You should see (xplane_atc_env) in your prompt now

# Upgrade pip
pip install --upgrade pip

# Install Python dependencies (this will take 5-10 minutes)
pip install -r requirements.txt
```

**Verify Python packages:**
```bash
pip list | grep -E "whisper|pyaudio|ollama|openai|anthropic|pyttsx3"
```

You should see:
- openai-whisper
- PyAudio
- ollama
- openai
- anthropic
- pyttsx3

### 3. Install Ollama for Local LLM (15 minutes)

Ollama provides local LLM inference without needing cloud API keys.

```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Verify installation
ollama --version

# Start Ollama service (if not already running)
sudo systemctl start ollama

# Enable Ollama to start on boot (optional)
sudo systemctl enable ollama

# Check Ollama is running
systemctl status ollama
```

**Pull the recommended model:**

```bash
# Pull Llama 3.1 8B (8GB download, ~10 minutes)
ollama pull llama3.1:8b-instruct-q4_K_M

# Verify model is downloaded
ollama list
```

**Alternative models** (choose one):

| Model | RAM | Quality | Speed | Command |
|-------|-----|---------|-------|---------|
| Llama 3.1 8B (Recommended) | 8GB | Excellent | Fast | `ollama pull llama3.1:8b-instruct-q4_K_M` |
| Qwen 2.5 14B (Better quality) | 14GB | Superior | Medium | `ollama pull qwen2.5:14b-instruct` |
| Phi-3 Medium (Faster) | 6GB | Good | Very Fast | `ollama pull phi3:medium` |
| Mistral 7B | 7GB | Excellent | Fast | `ollama pull mistral:7b-instruct-v0.3` |

**Test Ollama:**
```bash
ollama run llama3.1:8b-instruct-q4_K_M "You are an air traffic controller. Say 'cleared to land runway 27R'"
```

You should get an ATC-style response.

### 4. Configure the Project (5 minutes)

```bash
# Still in the project directory
cd /home/george/Documents/Python/inProgress/xPlane12-ATC

# Copy environment template
cp .env.example .env

# Edit the environment file
nano .env
```

**Edit `.env` file** - update these values:

```bash
# X-Plane Installation Path
XPLANE_PATH=/home/george/.steam/steam/steamapps/common/X-Plane 12

# LLM Provider (use ollama for local, or openai/anthropic for cloud)
LLM_PROVIDER=ollama

# Ollama Settings
OLLAMA_HOST=http://localhost:11434
OLLAMA_MODEL=llama3.1:8b-instruct-q4_K_M

# API Keys (only needed if using cloud providers)
# OPENAI_API_KEY=your_key_here
# ANTHROPIC_API_KEY=your_key_here

# Debug Mode
DEBUG=True
```

Save and exit (Ctrl+X, then Y, then Enter).

**Optional**: Edit `data/config.yaml` for more settings:
```bash
nano data/config.yaml
```

You can adjust:
- Whisper model size (`stt_model: "base"` or "tiny", "small", "medium")
- TTS speed (`tts_rate: 150`)
- Update frequency (`update_interval: 0.1`)

### 5. Initialize Airport Database (2 minutes)

```bash
# Create database from YAML files
python scripts/init_database.py

# You should see: "Database initialized successfully"
```

**Verify database:**
```bash
# Test database queries
python scripts/example_usage.py
```

You should see information about London Heathrow (EGLL) including runways, frequencies, and procedures.

### 6. Install XPPython3 Plugin (10 minutes)

XPPython3 allows Python plugins to run in X-Plane.

**Download XPPython3:**
1. Visit: https://xppython3.readthedocs.io/en/latest/usage/installation_plugin.html
2. Download the latest release (ZIP file)
3. Or use command line:
   ```bash
   cd ~/Downloads
   wget https://github.com/pbuckner/x-plane_plugins/releases/download/4-0-0/XPPython3-4.0.0.zip
   unzip XPPython3-4.0.0.zip
   ```

**Install XPPython3:**
```bash
# Set X-Plane path variable for convenience
export XPLANE_PATH="/home/george/.steam/steam/steamapps/common/X-Plane 12"

# Copy XPPython3 to X-Plane plugins
cp -r ~/Downloads/XPPython3 "$XPLANE_PATH/Resources/plugins/"

# Verify installation
ls "$XPLANE_PATH/Resources/plugins/XPPython3"
```

**Test XPPython3:**
1. Launch X-Plane 12
2. Wait for it to fully load
3. Check the menu bar - you should see **Plugins → Python3**
4. Quit X-Plane
5. Check `Log.txt`:
   ```bash
   grep -i "xppython3" "$XPLANE_PATH/Log.txt"
   ```
   Should show "XPPython3 initialized" or similar

### 7. Install ATC AI Plugin (5 minutes)

```bash
# Set paths
export XPLANE_PATH="/home/george/.steam/steam/steamapps/common/X-Plane 12"
export PROJECT_PATH="/home/george/Documents/Python/inProgress/xPlane12-ATC"
export PLUGIN_DIR="$XPLANE_PATH/Resources/plugins/PythonPlugins"

# Create PythonPlugins directory if it doesn't exist
mkdir -p "$PLUGIN_DIR"

# Copy plugin file
cp "$PROJECT_PATH/plugin/PI_xplane_atc_ai.py" "$PLUGIN_DIR/"

# Create symlinks so plugin can find modules and data
ln -sf "$PROJECT_PATH/src" "$PLUGIN_DIR/xplane_atc_src"
ln -sf "$PROJECT_PATH/data" "$PLUGIN_DIR/xplane_atc_data"
ln -sf "$PROJECT_PATH/logs" "$PLUGIN_DIR/xplane_atc_logs"

# Create logs directory if it doesn't exist
mkdir -p "$PROJECT_PATH/logs"

# Verify symlinks
ls -la "$PLUGIN_DIR" | grep xplane_atc
```

You should see the plugin file and three symlinks.

---

## Testing & Verification

### Test 1: Voice Input System

```bash
# Activate virtual environment if not already
source xplane_atc_env/bin/activate

# Test voice input
python tests/test_voice_input.py
```

**Instructions:**
1. Press **SPACE** to start recording
2. Say: "Request taxi to runway two seven right"
3. Release **SPACE**
4. Check if transcription matches what you said
5. Press **Q** to quit

**Troubleshooting:**
- **No microphone**: Run `python tests/test_voice_input.py --mode devices` to list devices
- **Poor accuracy**: Try speaking clearly, ensure quiet environment
- **Slow transcription**: Use smaller model in config.yaml (`stt_model: "tiny"`)

### Test 2: LLM Integration

```bash
python examples/test_llm_integration.py
```

**Expected output:**
- "LLM Client initialized with provider: ollama"
- Several test queries with ATC-style responses
- Response times (first one may be slow as model loads)

**Troubleshooting:**
- **Connection refused**: Check Ollama is running with `systemctl status ollama`
- **Model not found**: Verify with `ollama list`, re-pull if needed
- **Very slow**: First run loads model into RAM (30-60 seconds), subsequent runs are faster

### Test 3: ATC Logic

```bash
python examples/atc_demo.py
```

**Expected output:**
- Examples of Clearance Delivery conversations
- Examples of Ground Control conversations
- Examples of Tower conversations
- Proper ICAO phraseology

### Test 4: Database

```bash
python scripts/example_usage.py
```

**Expected output:**
- EGLL airport information
- Runway details (09L/27R, 09R/27L)
- Radio frequencies (Tower, Ground, ATIS)
- Procedures (SIDs and STARs)

### Test 5: X-Plane Plugin

**Launch X-Plane:**
1. Start X-Plane 12
2. Load a flight at EGLL London Heathrow
   - Any aircraft is fine
   - Choose any gate/ramp
3. Look for **Plugins → ATC AI** menu
4. Click **Enable/Disable** to activate
5. Click **Status** to see current flight data

**Check logs:**
```bash
# Terminal 1: X-Plane log
tail -f "$XPLANE_PATH/Log.txt" | grep -i atc

# Terminal 2: Plugin log
tail -f logs/xplane_atc.log
```

You should see:
- "XPlane ATC AI: Starting..."
- "FlightMonitor: Started"
- Current aircraft position, altitude, speed updates

---

## Configuration Options

### Adjusting Voice Recognition

Edit `data/config.yaml`:

```yaml
voice:
  stt_model: "base"  # Options: tiny, base, small, medium, large
  # tiny   = fastest, least accurate (~1GB)
  # base   = balanced (default, ~2GB)
  # small  = better accuracy (~5GB)
  # medium = high accuracy (~10GB)
  # large  = best accuracy (~15GB)
```

### Adjusting LLM Settings

Edit `data/config.yaml`:

```yaml
ai:
  temperature: 0.7  # 0.0-1.0 (higher = more creative, lower = more consistent)
  max_tokens: 200   # Max response length
  timeout: 30       # API timeout in seconds
```

### Adjusting TTS

Edit `data/config.yaml`:

```yaml
voice:
  tts_rate: 150   # Words per minute (100-200 typical)
  tts_volume: 0.9  # Volume (0.0-1.0)
```

---

## Common Issues

### Issue: PyAudio installation fails

**Solution:**
```bash
sudo apt-get install portaudio19-dev python3-dev
pip install --upgrade pip
pip install pyaudio
```

### Issue: Whisper model download is slow

**Solution:** This is normal - models are large (1-15GB). Use a smaller model:
```yaml
# In data/config.yaml
voice:
  stt_model: "tiny"  # Only 1GB
```

### Issue: Ollama responses are slow

**Solutions:**
1. First response is always slow (loading model) - wait 30-60 seconds
2. Subsequent responses should be fast (1-3 seconds)
3. If consistently slow, try smaller model:
   ```bash
   ollama pull phi3:medium
   # Update .env: OLLAMA_MODEL=phi3:medium
   ```

### Issue: X-Plane plugin doesn't load

**Check:**
1. XPPython3 is installed: `ls "$XPLANE_PATH/Resources/plugins/XPPython3"`
2. Plugin file exists: `ls "$XPLANE_PATH/Resources/plugins/PythonPlugins/PI_xplane_atc_ai.py"`
3. Symlinks are correct: `ls -la "$XPLANE_PATH/Resources/plugins/PythonPlugins/" | grep xplane_atc`
4. Check Log.txt for errors: `grep -i error "$XPLANE_PATH/Log.txt"`

### Issue: Microphone not working

**Test microphone:**
```bash
# Record test
arecord -d 5 test.wav
# Play back
aplay test.wav
```

**List audio devices:**
```bash
python tests/test_voice_input.py --mode devices
```

**Set specific device** in `data/config.yaml`:
```yaml
voice:
  input_device: 2  # Use device number from list
```

---

## Performance Optimization

### For Faster Transcription
- Use Whisper "tiny" or "base" model
- Consider using GPU for Whisper (requires CUDA setup)

### For Faster LLM Responses
- Use smaller model (phi3:medium)
- Reduce max_tokens to 100-150
- Increase temperature slightly (0.8-0.9) for shorter responses

### For Lower CPU Usage
- Increase X-Plane update interval to 0.2 in config.yaml
- Use smaller Whisper model
- Close other applications while flying

---

## Next Steps

Once everything is installed and tested:

1. **Read NEXT_STEPS.md** for integration guide
2. **Try voice pipeline**: `python tests/test_full_integration.py` (to be created)
3. **Test in X-Plane** with voice input
4. **Add more airports** using `data/airports/EGLL.yaml` as template

---

## Uninstallation

If you need to remove everything:

```bash
# Remove X-Plane plugin
rm "$XPLANE_PATH/Resources/plugins/PythonPlugins/PI_xplane_atc_ai.py"
rm "$XPLANE_PATH/Resources/plugins/PythonPlugins/xplane_atc_src"
rm "$XPLANE_PATH/Resources/plugins/PythonPlugins/xplane_atc_data"
rm "$XPLANE_PATH/Resources/plugins/PythonPlugins/xplane_atc_logs"

# Remove XPPython3 (optional)
rm -rf "$XPLANE_PATH/Resources/plugins/XPPython3"

# Remove Python environment
rm -rf xplane_atc_env

# Remove Ollama (optional)
sudo systemctl stop ollama
sudo systemctl disable ollama
sudo rm /usr/local/bin/ollama
rm -rf ~/.ollama

# Remove system packages (optional)
sudo apt-get remove portaudio19-dev python3-pyaudio espeak ffmpeg
```

---

## Getting Help

**Check in this order:**
1. Read error messages carefully
2. Check logs: `logs/xplane_atc.log` and `$XPLANE_PATH/Log.txt`
3. Review documentation in `docs/` folder
4. Test components individually to isolate the issue

**Useful commands:**
```bash
# Check Ollama status
systemctl status ollama

# Check Ollama models
ollama list

# Test Python imports
python -c "import whisper, pyaudio, pyttsx3; print('All imports OK')"

# View logs
tail -f logs/xplane_atc.log
```

---

**Setup complete!** You're ready to test and integrate the system. See **NEXT_STEPS.md** for what to do next.
