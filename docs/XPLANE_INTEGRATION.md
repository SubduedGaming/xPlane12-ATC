# X-Plane Integration Modules

This document describes the X-Plane integration layer for the ATC AI system.

## Overview

The integration layer connects the ATC AI system to X-Plane 12 using the XPPython3 plugin framework. It provides real-time monitoring of aircraft state at 10Hz and serves as the foundation for all ATC interactions.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      X-Plane 12                              │
│  ┌────────────────────────────────────────────────────┐     │
│  │          XPPython3 Plugin System                   │     │
│  │  ┌──────────────────────────────────────────┐     │     │
│  │  │     PI_xplane_atc_ai.py                  │     │     │
│  │  │  (Plugin Entry Point)                    │     │     │
│  │  │                                           │     │     │
│  │  │  ┌─────────────────────────────────┐    │     │     │
│  │  │  │    FlightMonitor                │    │     │     │
│  │  │  │  (10Hz State Tracking)          │    │     │     │
│  │  │  │                                  │    │     │     │
│  │  │  │  - DataRef Reading              │    │     │     │
│  │  │  │  - Thread-Safe State            │    │     │     │
│  │  │  │  - Performance Metrics          │    │     │     │
│  │  │  └─────────────────────────────────┘    │     │     │
│  │  │                                           │     │     │
│  │  │  Uses: datarefs.py, config.py            │     │     │
│  │  └──────────────────────────────────────────┘     │     │
│  └────────────────────────────────────────────────────┘     │
│                                                               │
│                    DataRef System                             │
│  (Real-time aircraft, weather, radio data)                   │
└─────────────────────────────────────────────────────────────┘
```

## Components

### 1. **src/datarefs.py** - DataRef Definitions

Defines all X-Plane DataRef paths and provides utility functions for data access.

**Key Classes:**
- `DataRefs` - Constants for all DataRef paths
- `DataRefTypes` - Type definitions (INT, FLOAT, DOUBLE, etc.)
- `DataRefRegistry` - Automatic type resolution

**Utility Functions:**
- `meters_to_feet()` / `feet_to_meters()`
- `mps_to_knots()` / `knots_to_mps()`
- `com_freq_to_mhz()` / `mhz_to_com_freq()`

**Example:**
```python
from datarefs import DataRefs, meters_to_feet

# Access DataRef paths
lat_path = DataRefs.LATITUDE  # "sim/flightmodel/position/latitude"
com_path = DataRefs.COM1_FREQ  # "sim/cockpit2/radios/actuators/com1_frequency_hz"

# Convert units
altitude_feet = meters_to_feet(1000)  # 3280.84 feet
speed_knots = mps_to_knots(50)        # 97.19 knots
```

**Categories:**
- Position: Latitude, longitude, elevation, heading
- Speed: Ground speed, IAS, TAS, vertical speed
- Altitude: MSL, AGL, indicated
- Aircraft State: On-ground, parking brake, gear, flaps
- Weather: Wind, pressure, visibility, temperature
- Radio: COM/NAV frequencies, transponder
- Navigation: GPS, autopilot

### 2. **src/flight_monitor.py** - Flight State Tracking

Continuously monitors aircraft state in a background thread at 10Hz.

**Key Classes:**
- `FlightState` - Dataclass holding current aircraft state
- `FlightMonitor` - Thread-based state monitoring system

**Features:**
- 10Hz update rate (configurable)
- Thread-safe state access using locks
- Automatic DataRef resolution and caching
- Comprehensive error handling
- Performance metrics tracking

**Example:**
```python
from flight_monitor import FlightMonitor
from config import Config

# Initialize
config = Config()
monitor = FlightMonitor(config)
monitor.start()

# Get current state (thread-safe)
state = monitor.get_state()
print(f"Altitude: {state.altitude_msl} ft MSL")
print(f"Ground Speed: {state.ground_speed} kt")
print(f"On Ground: {state.on_ground}")

# Convenience methods
if monitor.is_airborne():
    print("Aircraft is airborne")

if monitor.is_parked():
    print("Aircraft is parked")

# Get performance stats
stats = monitor.get_performance_stats()
print(f"Updates: {stats['update_count']}")
print(f"Errors: {stats['error_count']}")

# Cleanup
monitor.stop()
```

**FlightState Attributes:**

*Position:*
- `latitude`, `longitude` - Geographic coordinates (degrees)
- `elevation_msl` - Elevation above sea level (feet)
- `heading_true`, `heading_magnetic` - Heading (degrees)
- `pitch`, `roll` - Attitude (degrees)

*Speed:*
- `ground_speed` - Speed over ground (knots)
- `indicated_airspeed` - IAS (knots)
- `true_airspeed` - TAS (knots)
- `vertical_speed` - Climb/descent rate (feet/min)

*Altitude:*
- `altitude_msl` - Mean sea level altitude (feet)
- `altitude_agl` - Above ground level (feet)
- `altitude_indicated` - What pilot sees (feet)

*Aircraft State:*
- `on_ground` - On ground flag (boolean)
- `parking_brake` - Parking brake set (boolean)
- `gear_down` - Landing gear down (boolean)
- `flaps_ratio` - Flaps position (0.0-1.0)

*Weather:*
- `wind_speed`, `wind_direction` - Wind (knots, degrees)
- `barometer` - Pressure (inches Hg)
- `visibility` - Visibility (meters)
- `temperature` - Temperature (celsius)

*Radio:*
- `com1_frequency` - COM1 frequency (Hz)
- `com1_frequency_mhz` - COM1 frequency (MHz string)
- `transponder_code` - Squawk code
- `transponder_mode` - Mode (0=OFF, 2=ON, 3=ALT)

### 3. **plugin/PI_xplane_atc_ai.py** - XPPython3 Plugin

Main plugin entry point that integrates with X-Plane.

**Plugin Lifecycle:**
1. `XPluginStart()` - Initialize (load config, create monitor)
2. `XPluginEnable()` - Start monitoring (can be toggled)
3. `XPluginDisable()` - Stop monitoring
4. `XPluginStop()` - Clean up (called on X-Plane exit)

**Features:**
- Automatic path configuration
- Comprehensive logging to file and X-Plane log
- Menu integration in X-Plane UI
- Error handling with graceful degradation

**Menu Items:**
- Enable/Disable - Toggle plugin operation
- Status - Display current state in X-Plane log
- Settings - (Future) Configuration interface

**Installation:**
1. Copy `PI_xplane_atc_ai.py` to:
   ```
   X-Plane 12/Resources/plugins/PythonPlugins/PI_xplane_atc_ai.py
   ```

2. Ensure XPPython3 is installed in X-Plane 12

3. Launch X-Plane - plugin will auto-load

**Logs:**
- X-Plane log: `X-Plane 12/Log.txt` (search for "XPlane ATC AI")
- Plugin log: `project_root/logs/xplane_atc_ai.log`

## Configuration

The integration layer is configured via `data/config.yaml`:

```yaml
xplane:
  update_interval: 0.1   # 10Hz update rate
  plugin_path: "/path/to/X-Plane 12/Resources/plugins/PythonPlugins"
```

## Testing

### Unit Tests

Run integration tests (without X-Plane):
```bash
python3 tests/test_integration.py
```

This tests:
- DataRef definitions and structure
- Conversion functions accuracy
- FlightState creation
- Module imports

### X-Plane Testing

1. Install plugin in X-Plane
2. Launch X-Plane 12
3. Check `Log.txt` for startup messages:
   ```
   ======================================================================
   XPlane ATC AI: Starting plugin...
   ======================================================================
   XPlane ATC AI: Loading configuration...
   XPlane ATC AI: Configuration loaded (debug=True)
   XPlane ATC AI: Initializing flight monitor...
   XPlane ATC AI: Flight monitor initialized
   XPlane ATC AI: Creating menu...
   XPlane ATC AI: Menu created
   ======================================================================
   XPlane ATC AI: Plugin started successfully!
   ======================================================================
   ```

4. Enable plugin via menu: **Plugins → ATC AI → Enable**

5. Check status: **Plugins → ATC AI → Status**
   - View current aircraft state
   - Monitor update count
   - Check for errors

## Thread Safety

The FlightMonitor uses threading to avoid blocking X-Plane's main simulation loop:

- **Update Thread**: Runs at 10Hz, reads DataRefs, updates state
- **Main Thread**: All other code (ATC logic, voice, etc.)

Access to `FlightState` is protected by a lock:
```python
# Thread-safe access
state = monitor.get_state()  # Returns a copy, safe to use
```

**Warning:** Never call `xp.getDataX()` directly from background threads!
The FlightMonitor handles all DataRef reading in a thread-safe manner.

## Performance

**Update Rate:** 10Hz (configurable via `xplane.update_interval`)

**Metrics:**
- Updates per second: ~10
- Latency: <10ms per update
- CPU usage: <1% on modern systems
- Memory: ~10MB for state tracking

**Monitoring:**
```python
stats = monitor.get_performance_stats()
# {
#   'running': True,
#   'update_count': 1234,
#   'error_count': 0,
#   'datarefs_loaded': 35,
#   'update_rate_hz': 10.0
# }
```

## Error Handling

The integration layer includes comprehensive error handling:

1. **Missing DataRefs**: Logged but doesn't crash (graceful degradation)
2. **Read Errors**: Caught and logged, update continues
3. **Thread Errors**: Logged with throttling to avoid spam
4. **Plugin Errors**: All lifecycle methods wrapped in try/except

**Error Logging:**
- X-Plane console: `XPlane ATC AI: Error - ...`
- Plugin log file: Full stack trace with context
- Throttled: Max 1 error log per second to avoid spam

## Troubleshooting

### Plugin Won't Load

**Check:**
1. XPPython3 is installed: Look for "XPPython3" in `Log.txt`
2. Plugin file is in correct location
3. Python 3.10 or 3.11 is installed (not 3.12)
4. Check `Log.txt` for error messages

**Fix:**
```bash
# Verify XPPython3
grep -i "xppython" "X-Plane 12/Log.txt"

# Check plugin location
ls "X-Plane 12/Resources/plugins/PythonPlugins/PI_xplane_atc_ai.py"
```

### Plugin Loads But Doesn't Enable

**Check:**
1. Configuration file exists: `data/config.yaml`
2. Logs directory exists and is writable
3. Check `logs/xplane_atc_ai.log` for errors

**Fix:**
```bash
# Create missing directories
mkdir -p logs

# Check config exists
cat data/config.yaml
```

### DataRefs Not Found

**Symptoms:** Status shows "DataRefs Loaded: 0"

**Check:**
1. X-Plane 12 is fully loaded (not in menu)
2. Aircraft is loaded
3. Check `Log.txt` for "WARNING - Could not find dataref"

**Note:** Some DataRefs may not exist in all aircraft. This is normal.

### High Error Count

**Check:**
1. Status menu → Check error count
2. Review `logs/xplane_atc_ai.log`
3. Look for specific DataRef errors

**Common Causes:**
- Missing DataRefs in current aircraft
- X-Plane paused or in menu
- Thread timing issues

## Future Enhancements

Planned improvements:

1. **Command Injection**: Send commands to X-Plane (tune radios, etc.)
2. **Airport Detection**: Automatic airport lookup from position
3. **AI Traffic Monitoring**: Track other aircraft
4. **Weather Parsing**: Advanced weather interpretation
5. **Flight Plan Reading**: Access X-Plane flight plan
6. **Performance Optimization**: Reduce DataRef read count

## References

- [XPPython3 Documentation](https://xppython3.readthedocs.io/)
- [X-Plane DataRef Reference](https://developer.x-plane.com/datarefs/)
- [X-Plane Plugin SDK](https://developer.x-plane.com/sdk/)

## Support

For issues or questions:
1. Check `Log.txt` for error messages
2. Review `logs/xplane_atc_ai.log`
3. Run integration tests: `python3 tests/test_integration.py`
4. Enable debug mode in `data/config.yaml`
