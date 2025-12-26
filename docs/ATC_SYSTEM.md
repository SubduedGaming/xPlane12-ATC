# ATC Controller Logic System

## Overview

The ATC Controller Logic System is a comprehensive, production-ready implementation of Air Traffic Control communications for X-Plane 12. It provides realistic ATC interactions through:

- **Standard ICAO/FAA Phraseology** - Authentic radio communications
- **State Machine Architecture** - Smooth progression through ATC phases
- **Modular Controller Design** - Specialized controllers for each ATC phase
- **Context Awareness** - Tracks flight state and conversation history
- **LLM Integration** - Flexible responses using AI when needed
- **Extensible Framework** - Easy to add new controllers and features

## Architecture

### Core Components

```
src/atc/
├── phraseology.py           # Phraseology validation and formatting
├── controller.py            # Main controller and state machine
├── clearance_delivery.py    # Clearance Delivery controller
├── ground_control.py        # Ground Control controller
├── tower.py                 # Tower controller
└── __init__.py              # Package exports and factory
```

### State Machine

The system uses a state machine to progress through ATC phases:

```
CLEARANCE_DELIVERY → GROUND → TOWER → DEPARTURE → APPROACH
```

Each phase has a specialized controller that handles:
- Phase-specific phraseology
- State tracking
- Readback verification
- Handoffs to next phase

### Flight Phases

The system tracks aircraft flight phases independently:

```
COLD_AND_DARK → READY_FOR_TAXI → TAXIING → HOLDING_SHORT →
LINEUP → TAKEOFF_ROLL → AIRBORNE → CLIMBING → ...
```

Flight phase changes can trigger automatic ATC phase transitions.

## Components

### 1. Phraseology Module (`phraseology.py`)

Handles all ATC communication formatting and validation.

#### Key Classes

**PhoneticAlphabet**
- ICAO phonetic alphabet conversions
- Number pronunciation (Zero, One, Two, Tree, Fower, Fife, Six, Seven, Ait, Niner)

**Callsign**
- Parses aircraft callsigns (airline, civil registration, military, GA)
- Generates full and abbreviated radiotelephony forms
- Examples:
  - `AAL123` → "American One Two Tree" (full) / "American Two Tree" (short)
  - `N12345` → "November One Two Tree Fower Fife" (full) / "Tree Fower Fife" (short)
  - `G-ABCD` → "Golf dash Alpha Bravo Charlie Delta" (full) / "Charlie Delta" (short)

**RunwayDesignation**
- Formats runway numbers with proper pronunciation
- Handles position suffixes (L, R, C)
- Example: `27L` → "Two Seven Left"

**AltimeterSetting**
- Formats QNH in both inHg (US) and hPa (ICAO) formats
- Example: `29.92 inHg` → "altimeter Two Niner Niner Two"
- Example: `1013 hPa` → "QNH One Zero One Tree"

**ATCPhrase**
- Template-based phrase generation
- Standard phrases for all ATC phases
- Parameter substitution for dynamic content

**PhraseologyValidator**
- Extracts intent from pilot transmissions
- Validates readbacks against original instructions
- Detects errors in pilot communications

#### Utility Functions

```python
format_altitude(35000)      # "Tree Fife thousand"
format_heading(270)         # "Two Seven Zero"
format_frequency(121.7)     # "One Two One decimal Seven"
get_time_of_day()          # "morning", "afternoon", "evening"
```

### 2. Controller Module (`controller.py`)

Main ATC controller with state machine.

#### ATCController Class

The primary controller that orchestrates all ATC phases.

**Key Methods:**

```python
# Initialize a new flight
initialize_flight(flight_plan, airport_icao, runway, altimeter)

# Register specialized controllers
register_controller(phase, controller)

# Process pilot transmissions
process_transmission(transmission) -> response

# Update flight state
update_flight_phase(new_phase)
force_transition(new_atc_phase)

# Validate readbacks
validate_readback(readback) -> (is_valid, errors)

# Get status
get_status() -> dict
reset()
```

**Usage Example:**

```python
from src.atc import create_atc_system, FlightPlan

# Create system
atc = create_atc_system(config=config, llm_client=llm_client)

# Initialize flight
flight_plan = FlightPlan(
    callsign="AAL123",
    aircraft_type="B738",
    departure_airport="KJFK",
    destination_airport="KLAX",
    cruise_altitude=35000,
    route="DCT",
    squawk="1234"
)

atc.initialize_flight(flight_plan, "KJFK", "31L", 29.92)

# Process transmissions
response = atc.process_transmission("AAL123 request IFR clearance")
```

#### BaseATCController Class

Base class for all specialized controllers. Provides:
- LLM fallback integration
- Template formatting
- Logging
- Phase transition hooks (`on_enter`, `on_exit`)

#### Context Management

**ATCContext** dataclass tracks:
- Airport information (ICAO, runway, altimeter, wind)
- Flight plan details
- Current ATC and flight phases
- Clearance information
- Communication history
- Timestamps

### 3. Clearance Delivery Controller (`clearance_delivery.py`)

Handles IFR clearance delivery.

**Responsibilities:**
- Provide IFR clearances
- Assign squawk codes
- Verify departure procedures
- Provide altimeter settings
- Hand off to Ground Control

**Example Flow:**

```
PILOT: "Kennedy Delivery, American 123, request IFR clearance"

ATC:   "American Two Tree, Kennedy Delivery, cleared to KLAX airport,
        DEEZZ5 departure, climb and maintain Tree Fife thousand,
        squawk One Two Tree Fower, altimeter Two Niner Niner Two"

PILOT: "Cleared to KLAX, DEEZZ5 departure, maintain 35000, squawk 1234,
        American 123"

ATC:   "American Two Tree, readback correct, contact Ground on 121.7"
```

**Features:**
- Auto-generates squawk codes
- Validates clearance readbacks
- Detects missing/incorrect readback elements
- Graceful handling of "unable" responses

### 4. Ground Control Controller (`ground_control.py`)

Manages ground movement and taxi operations.

**Responsibilities:**
- Issue taxi clearances
- Manage ground traffic
- Provide hold short instructions
- Coordinate runway crossings
- Hand off to Tower

**Example Flow:**

```
PILOT: "Kennedy Ground, Delta 456, gate 23, ready to taxi"

ATC:   "Delta Fife Six, taxi to runway Two Two Right via A, B, D,
        hold short runway Two Two Right"

PILOT: "Taxi runway 22 Right via A, B, D, hold short, Delta 456"

ATC:   "Delta Fife Six, readback correct"

PILOT: "Delta 456, holding short 22 Right"

ATC:   "Delta Fife Six, roger"

PILOT: "Delta 456, ready for departure"

ATC:   "Delta Fife Six, contact Tower on 119.1"
```

**Features:**
- Auto-generates taxi routes (can be enhanced with airport diagrams)
- Progressive taxi instructions
- Position reports tracking
- Validates taxi clearance readbacks

### 5. Tower Controller (`tower.py`)

Manages runway operations and takeoff clearances.

**Responsibilities:**
- Issue line up and wait instructions
- Issue takeoff clearances
- Manage runway operations
- Handle go-arounds
- Hand off to Departure Control

**Example Flow:**

```
PILOT: "Kennedy Tower, United 789, ready for departure"

ATC:   "United Ait Niner, runway Zero Fower Left, line up and wait"

PILOT: "Runway 04 Left, line up and wait, United 789"

ATC:   "United Ait Niner, readback correct"

PILOT: "United 789, in position"

ATC:   "United Ait Niner, runway Zero Fower Left, cleared for takeoff,
        wind calm"

PILOT: "Cleared for takeoff runway 04 Left, United 789"

ATC:   "United Ait Niner, affirmative"

[Aircraft takes off]

PILOT: "United 789, airborne"

ATC:   "United Ait Niner, contact Departure on 125.05"
```

**Features:**
- Critical readback validation for takeoff clearances
- Runway conflict detection
- Traffic management
- Wind information in clearances
- Abort/reject takeoff handling

## Usage

### Basic Setup

```python
from src.atc import create_atc_system, FlightPlan
from src.config import Config

# Load configuration
config = Config()

# Create ATC system (includes LLM client if configured)
atc = create_atc_system(config=config)

# Create flight plan
flight_plan = FlightPlan(
    callsign="N12345",
    aircraft_type="C172",
    departure_airport="KJFK",
    destination_airport="KBOS",
    cruise_altitude=5500,
    route="DCT"
)

# Initialize flight
atc.initialize_flight(
    flight_plan=flight_plan,
    airport_icao="KJFK",
    runway="31L",
    altimeter=29.92
)
```

### Processing Transmissions

```python
# Process pilot transmission
response = atc.process_transmission("N12345 request clearance")
print(f"ATC: {response}")

# Update flight phase based on simulator state
atc.update_flight_phase(FlightPhase.TAXIING)

# Get current status
status = atc.get_status()
print(f"Phase: {status['atc_phase']}, Awaiting readback: {status['awaiting_readback']}")
```

### Manual Phase Control

```python
from src.atc import ATCPhase

# Force transition to specific phase
atc.force_transition(ATCPhase.TOWER)
```

### Individual Controllers

You can also use controllers individually:

```python
from src.atc import ClearanceDeliveryController, ATCContext, FlightPlan

controller = ClearanceDeliveryController(config=config)

context = ATCContext(
    airport_icao="KJFK",
    active_runway="31L",
    altimeter=29.92,
    flight_plan=flight_plan
)

response = controller.handle_transmission(
    transmission="N12345 request clearance",
    intent="request_clearance",
    context=context
)
```

## Configuration

The system uses the main application configuration:

```yaml
# data/config.yaml
atc:
  auto_acknowledge: true
  strict_phraseology: false  # Set true for realism
  default_callsign: "N12345"
  response_delay: 0.5  # seconds
```

## Integration Points

### LLM Integration

The system integrates with LLM clients for flexible responses:

```python
# LLM is used as fallback when:
# 1. No matching intent is found
# 2. Pilot says "unable" and coordination needed
# 3. Unusual situations requiring flexible responses

# Each controller can use LLM fallback:
response = self._use_llm_fallback(
    transmission=transmission,
    context=context,
    system_prompt="You are a Ground Controller..."
)
```

### X-Plane Plugin Integration

```python
# In X-Plane plugin:
from src.atc import create_atc_system

class ATCPlugin:
    def __init__(self):
        self.atc = create_atc_system()

    def on_voice_input(self, text):
        # Process voice-to-text input
        response = self.atc.process_transmission(text)

        # Convert response to speech
        self.speak(response)

    def on_flight_loop(self):
        # Update flight phase based on aircraft state
        if self.is_airborne():
            self.atc.update_flight_phase(FlightPhase.AIRBORNE)
```

## Extension Guide

### Adding a New Controller

1. Create controller file (e.g., `departure.py`)
2. Inherit from `BaseATCController`
3. Implement `handle_transmission()` method
4. Add to `ATCPhase` enum
5. Register in factory function

```python
# src/atc/departure.py
from .controller import BaseATCController, ATCContext

class DepartureController(BaseATCController):
    def handle_transmission(self, transmission, intent, context):
        # Handle departure control communications
        pass

    def on_enter(self, context):
        # Called when entering departure phase
        pass

# Register in __init__.py
from .departure import DepartureController

def create_atc_system(config=None, llm_client=None):
    controller = ATCController(config, llm_client)
    # ... other controllers ...
    departure = DepartureController(config, llm_client)
    controller.register_controller(ATCPhase.DEPARTURE, departure)
    return controller
```

### Adding Custom Phraseology

```python
# Add to ATCPhrase class
CUSTOM_PHRASES = {
    'weather': [
        "{facility} weather, {wind}, visibility {visibility}, {conditions}",
    ]
}

# Use in controller
phrase = ATCPhrase.format(
    'custom',
    'weather',
    facility='Kennedy',
    wind='270 at 10',
    visibility='10 miles',
    conditions='clear'
)
```

## Testing

Run the demo script:

```bash
python3 examples/atc_demo.py
```

This demonstrates:
- Phraseology utilities
- Clearance Delivery phase
- Ground Control phase
- Tower Control phase

## Future Enhancements

### Planned Features

1. **Departure Controller** - Handle climb instructions, vectors, frequency changes
2. **Approach Controller** - Manage descent, vectors to final, approach clearances
3. **ATIS Integration** - Automatic terminal information service
4. **Traffic Management** - Multi-aircraft coordination
5. **Airport Diagram Integration** - Realistic taxi routing
6. **Emergency Handling** - MAYDAY, PAN-PAN, emergency returns
7. **Weather Integration** - Dynamic weather reports, wind shear alerts
8. **Performance Monitoring** - Track response times, accuracy metrics

### Enhancement Ideas

- Voice emphasis/intonation markers for TTS
- Regional phraseology variations (US vs. ICAO)
- Non-standard phraseology learning mode
- Pilot error simulation for training
- Multi-language support
- Recording and replay of ATC sessions

## Architecture Patterns

### Strategy Pattern
Each controller implements the same interface but handles its phase differently.

### State Machine Pattern
Clear state transitions with defined entry/exit hooks.

### Template Method Pattern
BaseATCController provides structure, subclasses implement specifics.

### Factory Pattern
`create_atc_system()` assembles complete system with all dependencies.

## Performance Considerations

- **Lazy LLM Usage**: LLM only called when pattern matching fails
- **Context Pruning**: Old conversation history can be pruned to save memory
- **Caching**: Frequent phrases can be cached
- **Async Processing**: Ready for async/await integration

## Code Quality

- **Type Hints**: Full type annotations for IDE support
- **Docstrings**: Comprehensive documentation
- **Error Handling**: Graceful degradation
- **Logging**: Detailed logging at appropriate levels
- **Modularity**: Clean separation of concerns
- **Extensibility**: Easy to add new features

## License

Part of the XPlane ATC AI project.

## Contributors

XPlane ATC AI Team
