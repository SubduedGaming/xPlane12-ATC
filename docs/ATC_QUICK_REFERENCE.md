# ATC System Quick Reference

## Quick Start

```python
from src.atc import create_atc_system, FlightPlan

# 1. Create system
atc = create_atc_system()

# 2. Create flight plan
flight_plan = FlightPlan(
    callsign="N12345",
    aircraft_type="C172",
    departure_airport="KJFK",
    destination_airport="KBOS",
    cruise_altitude=5500
)

# 3. Initialize
atc.initialize_flight(flight_plan, "KJFK", "31L", 29.92)

# 4. Process transmissions
response = atc.process_transmission("N12345 request clearance")
```

## Common Patterns

### Clearance Delivery
```python
# Pilot requests clearance
"N12345 request IFR clearance"

# ATC provides clearance
"November Tree Fower Fife, cleared to KBOS airport..."

# Pilot reads back
"Cleared to KBOS, maintain 5500, squawk 1234, N12345"

# ATC verifies
"November Tree Fower Fife, readback correct, contact Ground..."
```

### Ground Control
```python
# Pilot requests taxi
"N12345 ready to taxi"

# ATC provides taxi clearance
"November Tree Fower Fife, taxi runway 31 Left via A, hold short..."

# Pilot at holding point
"N12345 holding short 31 Left"

# ATC hands off to tower
"November Tree Fower Fife, contact Tower on 118.7"
```

### Tower
```python
# Pilot ready
"N12345 ready for departure"

# ATC lineup
"November Tree Fower Fife, runway 31 Left, line up and wait"

# Pilot in position
"N12345 in position"

# ATC takeoff clearance
"November Tree Fower Fife, cleared for takeoff runway 31 Left"

# Pilot airborne
"N12345 airborne"

# ATC handoff
"November Tree Fower Fife, contact Departure on 125.05"
```

## ATC Phases

| Phase | Handles | Next Phase |
|-------|---------|------------|
| CLEARANCE_DELIVERY | IFR clearances, squawk codes | GROUND |
| GROUND | Taxi instructions, ground movement | TOWER |
| TOWER | Takeoff/landing clearances | DEPARTURE |
| DEPARTURE | Climb instructions, vectors | APPROACH |
| APPROACH | Descent, approach clearances | (landing) |

## Flight Phases

| Phase | Description |
|-------|-------------|
| COLD_AND_DARK | Aircraft shut down |
| READY_FOR_TAXI | Engines running, ready to move |
| TAXIING | Moving on ground |
| HOLDING_SHORT | At runway entrance |
| LINEUP | On runway, waiting |
| TAKEOFF_ROLL | Accelerating for takeoff |
| AIRBORNE | Just lifted off |
| CLIMBING | Climbing to altitude |

## Phraseology Examples

### Callsigns
```python
from src.atc import Callsign

Callsign("AAL123").full_form    # "American One Two Tree"
Callsign("AAL123").short_form   # "American Two Tree"
Callsign("N12345").full_form    # "November One Two Tree Fower Fife"
Callsign("N12345").short_form   # "Tree Fower Fife"
```

### Runways
```python
from src.atc import RunwayDesignation

RunwayDesignation("27L").spoken  # "Two Seven Left"
RunwayDesignation("09R").spoken  # "Zero Niner Right"
RunwayDesignation("33").spoken   # "Tree Tree"
```

### Altitudes
```python
from src.atc import format_altitude

format_altitude(5000)   # "Fife thousand"
format_altitude(10000)  # "One Zero thousand"
format_altitude(35000)  # "Tree Fife thousand"
```

### Headings
```python
from src.atc import format_heading

format_heading(90)   # "Zero Niner Zero"
format_heading(270)  # "Two Seven Zero"
```

### Frequencies
```python
from src.atc import format_frequency

format_frequency(121.7)    # "One Two One decimal Seven"
format_frequency(118.15)   # "One One Ait decimal One Fife"
```

## Controller Methods

### ATCController

| Method | Purpose |
|--------|---------|
| `initialize_flight(plan, airport, runway, alt)` | Start new flight |
| `process_transmission(text)` | Handle pilot transmission |
| `update_flight_phase(phase)` | Update aircraft state |
| `force_transition(atc_phase)` | Manually change ATC phase |
| `validate_readback(text)` | Check readback correctness |
| `get_status()` | Get current state |
| `reset()` | Clear all state |

### Specialized Controllers

All controllers implement:
- `handle_transmission(text, intent, context)` - Process transmission
- `on_enter(context)` - Phase entry hook
- `on_exit(context)` - Phase exit hook

## Configuration

```yaml
# data/config.yaml
atc:
  auto_acknowledge: true          # Auto-respond to simple transmissions
  strict_phraseology: false       # Require perfect phraseology
  default_callsign: "N12345"      # Default if not detected
  response_delay: 0.5             # Simulated radio delay (seconds)
```

## Intent Detection

The system automatically detects pilot intents:

| Intent | Trigger Words |
|--------|---------------|
| request_clearance | "request clearance", "ready for clearance" |
| request_taxi | "request taxi", "ready to taxi" |
| ready_takeoff | "ready for takeoff", "ready for departure" |
| holding_short | "holding short" |
| wilco | "wilco" |
| roger | "roger" |
| unable | "unable" |

## Error Handling

The system gracefully handles:
- Missing or incorrect readbacks
- Unrecognized intents (falls back to LLM)
- Out-of-sequence requests
- Missing flight plan data

## Integration Example

```python
# X-Plane Plugin Integration
class ATCPlugin:
    def __init__(self):
        self.config = Config()
        self.atc = create_atc_system(config=self.config)

    def on_voice_input(self, text):
        # Process voice-to-text
        response = self.atc.process_transmission(text)

        # Text-to-speech
        self.speak(response)

        # Update flight phase from sim data
        if self.aircraft_is_airborne():
            self.atc.update_flight_phase(FlightPhase.AIRBORNE)
```

## File Structure

```
src/atc/
├── __init__.py              # Package exports, factory function
├── phraseology.py           # 560 lines - Phraseology utilities
├── controller.py            # 470 lines - Main controller
├── clearance_delivery.py    # 360 lines - Clearance controller
├── ground_control.py        # 380 lines - Ground controller
└── tower.py                 # 460 lines - Tower controller

Total: ~2,500 lines of production-ready code
```

## API Summary

### Main Exports

```python
from src.atc import (
    # Factory
    create_atc_system,

    # Controllers
    ATCController,
    ClearanceDeliveryController,
    GroundControlController,
    TowerController,

    # Data Classes
    FlightPlan,
    ATCContext,
    ATCPhase,
    FlightPhase,

    # Phraseology
    Callsign,
    RunwayDesignation,
    AltimeterSetting,
    PhoneticAlphabet,

    # Utilities
    format_altitude,
    format_heading,
    format_frequency,
)
```

## Testing

```bash
# Run demo
python3 examples/atc_demo.py

# Test individual components
python3 -c "
from src.atc import Callsign
print(Callsign('AAL123').full_form)
"
```

## Common Issues

### "No controller registered for X"
Make sure you're using `create_atc_system()` which registers all controllers.

### Readback verification fails
Check that key elements (runway, altitude, squawk) are in the readback.

### LLM not being used
LLM is only used as fallback. Pattern matching handles most cases.

## Next Steps

1. **Integrate with X-Plane** - Connect to simulator data
2. **Add Voice** - Integrate STT/TTS
3. **Add LLM** - Configure LLM client for flexible responses
4. **Add Departure** - Create departure controller
5. **Add Approach** - Create approach controller

## Reference

- Full documentation: `docs/ATC_SYSTEM.md`
- Demo script: `examples/atc_demo.py`
- Configuration: `data/config.yaml`
