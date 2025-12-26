# Installation Guide - X-Plane Integration

Quick guide to install and test the X-Plane integration modules.

## Prerequisites

1. **X-Plane 12** installed and working
2. **Python 3.10 or 3.11** (NOT 3.12 - compatibility issues with XPPython3)
3. **XPPython3** plugin installed in X-Plane

## Step 1: Install XPPython3

If you haven't already:

1. Download XPPython3: https://xppython3.readthedocs.io/
2. Extract to: `X-Plane 12/Resources/plugins/XPPython3/`
3. Launch X-Plane and check `Log.txt` for XPPython3 messages

## Step 2: Install Python Dependencies

```bash
# Create virtual environment (optional but recommended)
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

**Core dependencies for X-Plane integration:**
- `pyyaml` - Configuration file reading
- `python-dotenv` - Environment variable management

## Step 3: Configure the System

1. Create `.env` file from template:
   ```bash
   cp .env.example .env
   ```

2. Verify `data/config.yaml` exists and has correct settings:
   ```yaml
   xplane:
     update_interval: 0.1
     plugin_path: "/path/to/X-Plane 12/Resources/plugins/PythonPlugins"
   ```

3. Update the `plugin_path` in `data/config.yaml` to match your X-Plane installation

## Step 4: Run Integration Tests

Test the modules work correctly (without X-Plane):

```bash
python3 tests/test_integration.py
```

Expected output:
```
======================================================================
X-PLANE INTEGRATION TEST
======================================================================

✓ DataRefs module structure OK
✓ Conversion functions OK
✓ Config module structure OK
✓ Core imports successful
✓ FlightState creation OK

======================================================================
ALL TESTS PASSED!
======================================================================
```

## Step 5: Install Plugin in X-Plane

### Option A: Symbolic Link (Recommended for Development)

```bash
# Linux/Mac
ln -s /home/george/Documents/Python/inProgress/xPlane12-ATC/plugin/PI_xplane_atc_ai.py \
      "$XPLANE_PATH/Resources/plugins/PythonPlugins/PI_xplane_atc_ai.py"

# This way you can edit the file and X-Plane will reload changes
```

### Option B: Copy Plugin File

```bash
# Copy the plugin file
cp plugin/PI_xplane_atc_ai.py \
   "$XPLANE_PATH/Resources/plugins/PythonPlugins/"

# Note: You'll need to recopy after making changes
```

### Option C: Set PYTHONPATH (Development)

Add this to your X-Plane XPPython3 configuration to avoid copying:

In `X-Plane 12/Resources/plugins/XPPython3/xppython3.ini`:
```ini
[PythonPath]
0=/home/george/Documents/Python/inProgress/xPlane12-ATC/plugin
```

Then X-Plane will find `PI_xplane_atc_ai.py` in your project directory.

## Step 6: Launch X-Plane

1. Start X-Plane 12
2. Load an aircraft at an airport
3. Check **Plugins** menu - you should see **ATC AI**

## Step 7: Verify Installation

### Check X-Plane Log

Open `X-Plane 12/Log.txt` and search for "XPlane ATC AI":

```
======================================================================
XPlane ATC AI: Starting plugin...
======================================================================
XPlane ATC AI: Loading configuration...
XPlane ATC AI: Configuration loaded (debug=True)
XPlane ATC AI: Initializing flight monitor...
FlightMonitor: Found dataref 'latitude'
FlightMonitor: Found dataref 'longitude'
... (more datarefs)
XPlane ATC AI: Flight monitor initialized
XPlane ATC AI: Creating menu...
XPlane ATC AI: Menu created
======================================================================
XPlane ATC AI: Plugin started successfully!
======================================================================
```

### Enable the Plugin

1. Click **Plugins → ATC AI → Enable**
2. Check log for:
   ```
   XPlane ATC AI: Enabling plugin...
   XPlane ATC AI: Starting flight monitor...
   FlightMonitor: Starting...
   FlightMonitor: Initialized 35 datarefs (0 missing)
   FlightMonitor: Started
   XPlane ATC AI: Plugin enabled successfully!
   ```

### Check Status

1. Click **Plugins → ATC AI → Status**
2. You should see:
   ```
   ======================================================================
   XPlane ATC AI - STATUS
   ======================================================================
   Plugin Version: 0.1.0-MVP
   Enabled: True
   Initialized: True
   Flight Monitor Running: True
   Updates: 1234
   Errors: 0
   DataRefs Loaded: 35
   Update Rate: 10.0 Hz

   Current Flight State:
     Position: 51.4700, -0.4543
     Altitude: 83 ft MSL
     Heading: 270°
     Ground Speed: 0 kt
     On Ground: True
     COM1: 119.900 MHz
   ======================================================================
   ```

## Step 8: Check Plugin Logs

The plugin creates detailed logs in your project directory:

```bash
# View plugin log
tail -f logs/xplane_atc_ai.log
```

Expected output:
```
2025-12-26 12:00:00,000 - __main__ - INFO - XPluginStart called
2025-12-26 12:00:00,001 - __main__ - INFO - Loading configuration
2025-12-26 12:00:00,002 - __main__ - INFO - Configuration loaded: XPlane ATC AI v0.1.0-MVP
2025-12-26 12:00:00,003 - __main__ - INFO - Initializing flight monitor
2025-12-26 12:00:00,010 - flight_monitor - INFO - FlightMonitor initialized
2025-12-26 12:00:00,015 - __main__ - INFO - Menu created successfully
2025-12-26 12:00:00,016 - __main__ - INFO - Plugin started successfully
```

## Troubleshooting

### Plugin Doesn't Appear in Menu

**Problem:** No "ATC AI" menu in Plugins menu

**Solutions:**
1. Check XPPython3 is installed: Look for "XPPython3" in `Log.txt`
2. Verify plugin file location: `Resources/plugins/PythonPlugins/PI_xplane_atc_ai.py`
3. Check file has `PI_` prefix (required by XPPython3)
4. Restart X-Plane

### Plugin Fails to Start

**Problem:** Plugin appears but has errors in `Log.txt`

**Solutions:**
1. Check Python version: `python3 --version` (should be 3.10 or 3.11)
2. Verify dependencies installed: `pip list | grep -E "(yaml|dotenv)"`
3. Check `data/config.yaml` exists
4. Create `logs/` directory: `mkdir -p logs`
5. Review error in `logs/xplane_atc_ai.log`

### Configuration Not Found

**Problem:** "Configuration file not found" error

**Solutions:**
1. Verify file exists: `ls data/config.yaml`
2. Check file permissions: `chmod 644 data/config.yaml`
3. Ensure project structure is correct:
   ```
   project_root/
   ├── plugin/PI_xplane_atc_ai.py
   ├── src/
   │   ├── datarefs.py
   │   ├── flight_monitor.py
   │   └── config.py
   └── data/config.yaml
   ```

### DataRefs Not Loading

**Problem:** "DataRefs Loaded: 0" in status

**Solutions:**
1. Ensure aircraft is fully loaded (not in menu)
2. Wait a few seconds after loading
3. Check specific dataref errors in `Log.txt`
4. Some aircraft may not have all datarefs (normal)

### Import Errors

**Problem:** "ModuleNotFoundError" in logs

**Solutions:**
1. Install missing package: `pip install <package>`
2. Check virtual environment is activated
3. Verify `src/` directory is in path (plugin handles this automatically)

## Testing the Integration

Once installed and enabled:

1. **Monitor Updates:**
   - Taxi around the airport
   - Watch the update count increase in Status menu
   - Verify ground speed changes

2. **Test Radio Frequency:**
   - Tune COM1 radio in X-Plane
   - Check Status - COM1 frequency should update

3. **Test Flight State:**
   - Take off
   - Check Status shows "On Ground: False"
   - Verify altitude increases

4. **Check Performance:**
   - Run for several minutes
   - Check Status for error count (should be 0)
   - Verify update rate is 10Hz

## Next Steps

Once the integration is working:

1. **Add Voice Input** - Implement push-to-talk and Whisper STT
2. **Add ATC Logic** - Create ATC controller and phraseology
3. **Add Text-to-Speech** - Implement ATC voice responses
4. **Add AI Integration** - Connect to LLM for intelligent responses

## Uninstallation

To remove the plugin:

```bash
# Remove plugin file
rm "$XPLANE_PATH/Resources/plugins/PythonPlugins/PI_xplane_atc_ai.py"

# Or remove symlink
unlink "$XPLANE_PATH/Resources/plugins/PythonPlugins/PI_xplane_atc_ai.py"
```

Restart X-Plane and the plugin will be gone.

## Support

For help:
1. Check this guide
2. Review `docs/XPLANE_INTEGRATION.md` for technical details
3. Run integration tests: `python3 tests/test_integration.py`
4. Check logs: `logs/xplane_atc_ai.log` and `X-Plane 12/Log.txt`
