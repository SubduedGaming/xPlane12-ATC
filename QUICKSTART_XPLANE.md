# Quick Start - X-Plane Integration

This guide gets you up and running with the X-Plane integration in 5 minutes.

## Prerequisites

- X-Plane 12 installed
- XPPython3 plugin installed
- Python 3.10 or 3.11

## 1. Test the Modules (30 seconds)

```bash
# Run integration tests
python3 tests/test_integration.py
```

Expected output:
```
======================================================================
X-PLANE INTEGRATION TEST
======================================================================

✓ DataRefs module structure OK
✓ Conversion functions OK
✓ Core imports successful
✓ FlightState creation OK

======================================================================
ALL TESTS PASSED!
======================================================================
```

## 2. Update Configuration (1 minute)

Edit `data/config.yaml` and set your X-Plane path:

```yaml
xplane:
  update_interval: 0.1
  plugin_path: "/path/to/X-Plane 12/Resources/plugins/PythonPlugins"
```

## 3. Install Plugin (2 minutes)

Copy the plugin to X-Plane:

```bash
cp plugin/PI_xplane_atc_ai.py \
   "/path/to/X-Plane 12/Resources/plugins/PythonPlugins/"
```

Or create a symlink for development:

```bash
ln -s $(pwd)/plugin/PI_xplane_atc_ai.py \
      "/path/to/X-Plane 12/Resources/plugins/PythonPlugins/"
```

## 4. Launch X-Plane (2 minutes)

1. Start X-Plane 12
2. Load any aircraft at any airport
3. Check menu: **Plugins → ATC AI**
4. Click **Enable**

## 5. Verify It's Working (1 minute)

Click **Plugins → ATC AI → Status**

You should see:
```
======================================================================
XPlane ATC AI - STATUS
======================================================================
Plugin Version: 0.1.0-MVP
Enabled: True
Flight Monitor Running: True
Updates: 500+
Errors: 0
DataRefs Loaded: 35
Update Rate: 10.0 Hz

Current Flight State:
  Position: XX.XXXX, YY.YYYY
  Altitude: XXX ft MSL
  Heading: XXX°
  Ground Speed: X kt
  On Ground: True/False
  COM1: XXX.XXX MHz
======================================================================
```

## Troubleshooting

### Plugin doesn't appear in menu

```bash
# Check X-Plane log for errors
tail -n 100 "/path/to/X-Plane 12/Log.txt" | grep -i "atc"
```

### Plugin fails to start

```bash
# Check plugin log
tail -n 50 logs/xplane_atc_ai.log
```

### Missing dependencies

```bash
# Install required packages
pip install pyyaml python-dotenv
```

## What's Next?

Once the integration is working:

1. Read `docs/XPLANE_INTEGRATION.md` for technical details
2. Review `docs/INSTALLATION.md` for advanced setup
3. Check `docs/PHASE2_SUMMARY.md` for feature overview

## Key Files

- **src/datarefs.py** - DataRef definitions
- **src/flight_monitor.py** - Flight state monitoring
- **plugin/PI_xplane_atc_ai.py** - X-Plane plugin entry point
- **data/config.yaml** - Configuration settings

## Support

If you encounter issues:
1. Run tests: `python3 tests/test_integration.py`
2. Check logs: `logs/xplane_atc_ai.log`
3. Review X-Plane log: `X-Plane 12/Log.txt`
4. See troubleshooting: `docs/INSTALLATION.md`

---

**Status:** Phase 2 Complete - X-Plane integration ready for testing!
