# X-Plane 12 AI ATC System

An AI-powered Air Traffic Control (ATC) communication system for X-Plane 12 with voice recognition, natural language processing, and realistic ICAO phraseology.

## Project Status: Development Phase - Core Components Complete ✅

### What's Working
- ✅ Complete project structure
- ✅ X-Plane 12 plugin integration (XPPython3)
- ✅ Flight data monitoring (35+ parameters at 10Hz)
- ✅ Voice input system (Whisper STT with aviation vocabulary)
- ✅ Text-to-speech output (pyttsx3)
- ✅ LLM integration (Ollama, OpenAI, Anthropic support)
- ✅ ATC phraseology engine (ICAO-compliant)
- ✅ ATC controllers (Clearance Delivery, Ground, Tower)
- ✅ Airport database with complete EGLL Heathrow data

### What's Next
- ⏸️ Integration testing between all components
- ⏸️ X-Plane plugin testing in simulator
- ⏸️ Voice pipeline optimization
- ⏸️ Adding more airports (KJFK, KLAX, etc.)
- ⏸️ Approach and Departure controllers
- ⏸️ UI/Menu system improvements
- ⏸️ Performance optimization

## Features

### 🎙️ Voice Recognition
- **Push-to-talk** voice input (configurable key)
- **OpenAI Whisper** speech-to-text with aviation vocabulary hints
- **16kHz optimized** audio processing
- **Realistic ATC commands** recognition

### 🤖 AI-Powered Responses
- **Multi-provider LLM support**:
  - Local models via **Ollama** (Llama 3.1, Mistral, Qwen, etc.)
  - Cloud models via **OpenAI** (GPT-4, GPT-3.5)
  - Cloud models via **Anthropic** (Claude 3.5 Sonnet)
- **Aviation-specific prompts** for each ATC position
- **Context-aware** responses based on flight state
- **Fallback to rule-based** responses when LLM unavailable

### 📡 ATC Positions
- **Clearance Delivery** - IFR clearances, squawk codes
- **Ground Control** - Taxi instructions, hold short commands
- **Tower** - Takeoff/landing clearances
- **Departure** *(coming soon)* - Initial climb instructions
- **Approach** *(coming soon)* - Landing sequence management

### ✈️ X-Plane Integration
- Real-time flight data monitoring (position, altitude, speed, heading)
- Weather integration (wind, pressure, visibility)
- Radio frequency awareness
- Aircraft state tracking (on ground, taxiing, airborne)

### 🌍 Airport Support
- **EGLL** London Heathrow - COMPLETE
  - 4 runways with ILS CAT-III
  - 14 frequencies (Tower, Ground, ATIS, Approach)
  - 14 taxiways with routing
  - 10 procedures (6 SIDs, 4 STARs)
- **More airports coming**: KJFK, KLAX, LFPG, KORD

## System Requirements

### Hardware
- **Minimum**: 8GB RAM, 4-core CPU, microphone
- **Recommended**: 16GB+ RAM, 8+ core CPU, GPU (for larger LLM models)
- **Your System**: RTX 5070 Ti 16GB, 64GB RAM, Ryzen 9 9950X ✅ EXCELLENT

### Software
- **X-Plane 12** (Steam or standalone)
- **Python 3.10 or 3.11** (not 3.12 - compatibility issues)
- **XPPython3** plugin
- **Operating System**: Linux (tested), macOS, Windows

### For Local LLM (Recommended for your system)
- **Ollama** installed
- **Recommended model**: Llama 3.1 8B Instruct (~8GB RAM)
- **Alternative**: Qwen 2.5 7B or Mistral 7B

### For Cloud LLM (Alternative)
- OpenAI API key (~$0.15-0.60/hour)
- OR Anthropic API key (similar pricing)

## Quick Start

### 1. Install System Dependencies

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install -y portaudio19-dev python3-pyaudio espeak ffmpeg
```

**Arch Linux:**
```bash
sudo pacman -S portaudio python-pyaudio espeak-ng ffmpeg
```

### 2. Set Up Python Environment

```bash
cd /home/george/Documents/Python/inProgress/xPlane12-ATC

# Create virtual environment
python3 -m venv xplane_atc_env

# Activate it
source xplane_atc_env/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Install Ollama (for local LLM)

```bash
# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Pull recommended model (8GB download)
ollama pull llama3.1:8b-instruct-q4_K_M
```

### 4. Configure the Project

```bash
# Copy environment template
cp .env.example .env

# Edit .env with your settings
nano .env
```

Update these in `.env`:
- `XPLANE_PATH=/home/george/.steam/steam/steamapps/common/X-Plane 12`
- `LLM_PROVIDER=ollama`
- `OLLAMA_MODEL=llama3.1:8b-instruct-q4_K_M`

### 5. Initialize Airport Database

```bash
python scripts/init_database.py
```

### 6. Install XPPython3 Plugin

**Download XPPython3:**
1. Visit: https://xppython3.readthedocs.io/
2. Download latest version
3. Extract to: `/home/george/.steam/steam/steamapps/common/X-Plane 12/Resources/plugins/`

**Install ATC Plugin:**
```bash
# Copy plugin to X-Plane
cp plugin/PI_xplane_atc_ai.py "/home/george/.steam/steam/steamapps/common/X-Plane 12/Resources/plugins/PythonPlugins/"

# Create symlink to src directory (so plugin can find modules)
ln -s "$(pwd)/src" "/home/george/.steam/steam/steamapps/common/X-Plane 12/Resources/plugins/PythonPlugins/xplane_atc_src"
```

### 7. Test Individual Components

**Test Voice System:**
```bash
python tests/test_voice_input.py
# Press SPACE to record, Q to quit
```

**Test LLM:**
```bash
python examples/test_llm_integration.py
```

**Test ATC Logic:**
```bash
python examples/atc_demo.py
```

**Test Database:**
```bash
python scripts/example_usage.py
```

## Project Structure

```
xPlane12-ATC/
├── plugin/                          # X-Plane plugin
│   ├── PythonPlugins/
│   └── PI_xplane_atc_ai.py         # Main plugin file
│
├── src/                             # Core application
│   ├── config.py                    # Configuration management
│   ├── datarefs.py                  # X-Plane data definitions
│   ├── flight_monitor.py            # Flight state tracking
│   │
│   ├── voice/                       # Voice I/O
│   │   ├── audio_input.py          # Microphone handling
│   │   ├── speech_to_text.py       # Whisper STT
│   │   └── text_to_speech.py       # pyttsx3 TTS
│   │
│   ├── atc/                         # ATC logic
│   │   ├── phraseology.py          # ICAO phraseology
│   │   ├── controller.py           # Main controller
│   │   ├── clearance_delivery.py   # CD position
│   │   ├── ground_control.py       # GC position
│   │   └── tower.py                # TWR position
│   │
│   ├── ai/                          # LLM integration
│   │   ├── llm_client.py           # Multi-provider LLM client
│   │   └── prompts.py              # Aviation prompts
│   │
│   └── database/                    # Airport data
│       ├── models.py               # Database schema
│       └── airport_data.py         # Query functions
│
├── data/                            # Configuration & data
│   ├── config.yaml                 # App configuration
│   └── airports/
│       └── EGLL.yaml               # Heathrow data
│
├── tests/                           # Test scripts
├── examples/                        # Usage examples
├── docs/                            # Documentation
└── scripts/                         # Utility scripts
```

## Documentation

- **[SETUP.md](SETUP.md)** - Detailed setup instructions
- **[PROJECT_STATUS.md](PROJECT_STATUS.md)** - Current development status
- **[NEXT_STEPS.md](NEXT_STEPS.md)** - What to do next

### Component Docs
- **[docs/XPLANE_INTEGRATION.md](docs/XPLANE_INTEGRATION.md)** - X-Plane plugin details
- **[docs/LLM_INTEGRATION.md](docs/LLM_INTEGRATION.md)** - LLM system guide
- **[docs/ATC_SYSTEM.md](docs/ATC_SYSTEM.md)** - ATC logic documentation
- **[docs/DATABASE.md](docs/DATABASE.md)** - Airport database guide
- **[VOICE_SYSTEM_SETUP.md](VOICE_SYSTEM_SETUP.md)** - Voice setup guide

## Usage

### In X-Plane

1. Launch X-Plane 12
2. Load flight at EGLL (Heathrow)
3. Check **Plugins → ATC AI** menu
4. Enable the plugin
5. Press **V** (push-to-talk) and speak ATC commands

### Example Commands

```
"Request IFR clearance to Paris"
"Ready to taxi"
"Holding short runway 27R"
"Ready for departure"
"Request takeoff clearance"
```

## Development Roadmap

### Phase 1: Core Foundation ✅ COMPLETE
- [x] Project structure
- [x] Configuration system
- [x] X-Plane integration
- [x] Voice input/output
- [x] LLM integration
- [x] Basic ATC logic

### Phase 2: Integration & Testing ⏸️ NEXT
- [ ] End-to-end testing
- [ ] Voice pipeline optimization
- [ ] X-Plane plugin testing
- [ ] Bug fixes and polish

### Phase 3: Expansion 🔜 FUTURE
- [ ] More airports (KJFK, KLAX, etc.)
- [ ] Approach/Departure controllers
- [ ] Emergency procedures
- [ ] UI improvements
- [ ] Performance optimization

### Phase 4: Production Ready 🎯 GOAL
- [ ] Comprehensive testing
- [ ] Documentation complete
- [ ] Installation automation
- [ ] Beginner-friendly setup
- [ ] Community release

## Contributing

This is currently in active development. Check `PROJECT_STATUS.md` for current work.

## License

[To be determined]

## Acknowledgments

- **X-Plane 12** by Laminar Research
- **XPPython3** by Peter Buckner
- **OpenAI Whisper** for speech recognition
- **Ollama** for local LLM inference
- Real-world ATC data from NATS UK, OurAirports, SkyVector

## Support

For issues or questions, see the documentation in the `docs/` directory.

---

**Built for production-ready X-Plane 12 AI ATC communication**
