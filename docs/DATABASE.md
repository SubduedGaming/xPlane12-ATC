# Airport Database System Documentation

## Overview

The airport database system provides structured storage and efficient querying of airport data including runways, taxiways, frequencies, and procedures. It uses SQLAlchemy ORM with SQLite for easy integration with the X-Plane 12 ATC system.

## Architecture

### Database Schema

The database consists of five main tables:

1. **airports** - Core airport information
2. **runways** - Runway configurations and ILS data
3. **taxiways** - Ground movement routes and connections
4. **frequencies** - Radio frequencies (tower, ground, ATIS, etc.)
5. **procedures** - SIDs, STARs, and approach procedures

### File Structure

```
xPlane12-ATC/
├── src/database/
│   ├── __init__.py
│   ├── models.py           # SQLAlchemy database models
│   └── airport_data.py     # Query functions and data access
├── data/
│   ├── airports/
│   │   ├── EGLL.yaml       # London Heathrow configuration
│   │   └── [other airports].yaml
│   └── airports.db         # SQLite database (generated)
├── scripts/
│   ├── init_database.py    # Database initialization script
│   └── test_database_structure.py  # Validation script
└── docs/
    └── DATABASE.md         # This file
```

## Database Models

### Airport Model

Stores core airport information.

**Fields:**
- `icao` (String) - 4-letter ICAO code (unique)
- `iata` (String) - 3-letter IATA code (optional)
- `name` (String) - Full airport name
- `latitude` (Float) - Airport latitude
- `longitude` (Float) - Airport longitude
- `elevation_ft` (Integer) - Field elevation in feet
- `city` (String) - City location
- `country` (String) - Country
- `timezone` (String) - Timezone identifier

**Relationships:**
- One-to-many with runways, taxiways, frequencies, procedures

### Runway Model

Stores runway configurations including ILS information.

**Fields:**
- `designation` (String) - Runway designation (e.g., "09L", "27R")
- `length_ft` (Integer) - Runway length in feet
- `width_ft` (Integer) - Runway width in feet
- `heading` (Integer) - Magnetic heading in degrees
- `latitude` (Float) - Threshold latitude
- `longitude` (Float) - Threshold longitude
- `elevation_ft` (Integer) - Threshold elevation
- `surface_type` (String) - Surface material (ASPHALT, CONCRETE, etc.)
- `has_ils` (Boolean) - ILS availability
- `ils_identifier` (String) - ILS identifier (e.g., "I-RR")
- `ils_frequency` (Float) - ILS frequency in MHz
- `ils_category` (String) - ILS category (CAT-I, CAT-II, CAT-III)
- `precision_approach` (Boolean) - Precision approach capability

### Taxiway Model

Stores taxiway routes and ground movement information.

**Fields:**
- `name` (String) - Taxiway designation (e.g., "A", "B", "A6")
- `type` (String) - Type (MAIN, RAPID_EXIT, APRON)
- `connects_from` (String) - Origin point
- `connects_to` (String) - Destination point
- `route_description` (Text) - Detailed route description
- `has_centerline_lights` (Boolean) - Centerline lighting
- `has_edge_lights` (Boolean) - Edge lighting
- `has_stop_bars` (Boolean) - Stop bar presence
- `width_ft` (Integer) - Taxiway width

### Frequency Model

Stores radio frequencies for ATC communications.

**Fields:**
- `type` (String) - Frequency type (TOWER, GROUND, ATIS, APPROACH, etc.)
- `frequency` (Float) - Frequency in MHz
- `callsign` (String) - Radio callsign
- `designation` (String) - Additional designation (e.g., "GMC 1", "GMC 2")
- `coverage_area` (String) - Coverage area description

### Procedure Model

Stores standard procedures (SIDs, STARs, approaches).

**Fields:**
- `type` (String) - Procedure type (SID, STAR, APPROACH)
- `name` (String) - Procedure name
- `runway` (String) - Associated runway (or "ALL")
- `description` (Text) - Procedure description
- `initial_waypoint` (String) - First waypoint
- `final_waypoint` (String) - Last waypoint
- `transitions` (String) - Available transitions

## Usage

### 1. Initialize Database

First time setup:

```bash
# Install dependencies
pip install -r requirements.txt

# Create and populate database
python scripts/init_database.py
```

The script will:
1. Create the SQLite database (`data/airports.db`)
2. Create all tables
3. Load all YAML files from `data/airports/`
4. Import airport data into the database

**Options:**
```bash
# Force overwrite existing database
python scripts/init_database.py --force

# Specify custom paths
python scripts/init_database.py --db-path /path/to/db.db --airports-dir /path/to/yamls
```

### 2. Query Airport Data

```python
from database.models import create_database, get_session
from database.airport_data import AirportDataManager

# Connect to database
engine = create_database("data/airports.db")
session = get_session(engine)

# Create data manager
manager = AirportDataManager(session)

# Get airport information
airport = manager.get_airport_by_icao("EGLL")
print(f"{airport.icao} - {airport.name}")
print(f"Location: {airport.latitude}, {airport.longitude}")

# Get runways
runways = manager.get_runways("EGLL")
for runway in runways:
    print(f"Runway {runway.designation}: {runway.length_ft}ft, heading {runway.heading}°")
    if runway.has_ils:
        print(f"  ILS: {runway.ils_identifier} - {runway.ils_frequency} MHz")

# Get frequencies
frequencies = manager.get_all_frequencies_dict("EGLL")
for freq_type, freqs in frequencies.items():
    print(f"\n{freq_type}:")
    for freq in freqs:
        print(f"  {freq['frequency']} MHz - {freq['callsign']}")

# Get complete airport data
data = manager.get_airport_complete_data("EGLL")
print(data)
```

### 3. Common Query Examples

```python
# Find airports by name
airports = manager.search_airports_by_name("Heathrow")

# Get specific runway
runway = manager.get_runway_by_designation("EGLL", "27R")

# Get reciprocal runway
runway_09L = manager.get_runway_by_designation("EGLL", "09L")
runway_27R = manager.get_reciprocal_runway("EGLL", "09L")

# Get ILS-equipped runways
ils_runways = manager.get_ils_runways("EGLL")

# Get active runways based on wind
active_runways = manager.get_active_runways("EGLL", wind_direction=270)

# Get tower frequency
tower_freq = manager.get_tower_frequency("EGLL")

# Get all ground frequencies
ground_freqs = manager.get_frequency_by_type("EGLL", "GROUND")

# Get SIDs for a runway
sids = manager.get_sids("EGLL", runway="27R")

# Get taxiway routes
route = manager.get_taxiway_routes("EGLL", from_point="27R", to_point="Terminal 5")
```

## Adding New Airports

### 1. Create YAML Configuration

Create a new YAML file in `data/airports/` (e.g., `KJFK.yaml`):

```yaml
airport:
  icao: KJFK
  iata: JFK
  name: John F. Kennedy International Airport
  city: New York
  country: United States
  latitude: 40.6413
  longitude: -73.7781
  elevation_ft: 13
  timezone: America/New_York

runways:
  - designation: 04L
    length_ft: 12079
    width_ft: 200
    heading: 40
    surface_type: ASPHALT
    has_ils: true
    ils_identifier: I-JFK
    ils_frequency: 109.50
    ils_category: CAT-II
    # ... more runway data

taxiways:
  - name: A
    type: MAIN
    connects_from: Runways
    connects_to: Terminals
    # ... more taxiway data

frequencies:
  - type: TOWER
    frequency: 123.90
    callsign: Kennedy Tower
    # ... more frequency data

procedures:
  - type: SID
    name: DEEZZ5
    runway: 04L
    # ... more procedure data
```

### 2. Re-initialize Database

```bash
python scripts/init_database.py --force
```

The new airport will be automatically imported.

## Data Sources

Airport data should be sourced from official publications:

1. **Official Charts**: Jeppesen, NATS AIP, FAA charts
2. **AIP (Aeronautical Information Publication)**: Country-specific AIP documents
3. **Aviation Databases**: OurAirports, SkyVector, Navigraph
4. **Flight Simulation Data**: X-Plane data, MSFS data (for simulation use)

**Important**: Always verify frequencies and procedures with current publications. Data can change due to NOTAM or permanent updates.

### Data for EGLL (London Heathrow)

The included EGLL data was compiled from:
- NATS UK AIP
- Heathrow Airport official documentation
- Aviation databases (OurAirports, SkyVector)
- Flight simulation sources

**Note**: Data is marked "for flight simulation use only" - always verify with official sources for real-world operations.

## Testing

### Verify Database Structure

```bash
python scripts/test_database_structure.py
```

This script validates:
- Python syntax of all database modules
- YAML file format and required fields
- Database schema completeness
- Query function availability

### Manual Testing

```python
# Test database creation
from database.models import create_database, get_session

engine = create_database("test.db")
session = get_session(engine)

# Test data import
from scripts.init_database import import_airport

success = import_airport(session, "data/airports/EGLL.yaml")
print(f"Import successful: {success}")

# Test queries
from database.airport_data import AirportDataManager

manager = AirportDataManager(session)
airport = manager.get_airport_by_icao("EGLL")
assert airport is not None
assert airport.icao == "EGLL"
print("All tests passed!")
```

## Integration with ATC System

### Example: Get Active Runway Configuration

```python
def get_active_configuration(icao: str, wind_direction: int, wind_speed: int):
    """Determine active runway configuration based on weather."""
    manager = AirportDataManager(session)

    # Get active runways based on wind
    active_runways = manager.get_active_runways(icao, wind_direction)

    # For parallel runways, select landing/departure pair
    # (implement airport-specific logic here)

    return {
        "landing_runway": active_runways[0].designation,
        "departure_runway": active_runways[1].designation,
        "tower_freq": manager.get_tower_frequency(icao),
        "ground_freq": manager.get_ground_frequency(icao),
    }
```

### Example: Generate Taxi Instructions

```python
def get_taxi_route(icao: str, from_runway: str, to_terminal: str):
    """Get taxi routing from runway to terminal."""
    manager = AirportDataManager(session)

    # Get possible routes
    routes = manager.get_taxiway_routes(icao, from_runway, to_terminal)

    if routes:
        taxiway_names = [route.name for route in routes]
        return f"Taxi via {', '.join(taxiway_names)}"
    else:
        return "Taxi to parking via available taxiways"
```

## Performance Considerations

- SQLite is suitable for read-heavy operations (querying airport data)
- Database file is small (<10MB for 100+ airports)
- Session should be reused across multiple queries
- Indexes on `icao`, `type` fields improve query performance
- Consider connection pooling for multi-threaded applications

## Extending the Database

### Adding New Fields

1. Update model in `src/database/models.py`:
```python
class Airport(Base):
    # ... existing fields
    magnetic_variation = Column(Float, nullable=True)  # New field
```

2. Add field to YAML template:
```yaml
airport:
  magnetic_variation: -1.2  # degrees west
```

3. Re-create database:
```bash
python scripts/init_database.py --force
```

### Adding New Tables

1. Define model in `models.py`:
```python
class Parking(Base):
    __tablename__ = "parking"
    id = Column(Integer, primary_key=True)
    airport_id = Column(Integer, ForeignKey("airports.id"))
    # ... more fields
```

2. Add relationship to Airport model
3. Update query functions in `airport_data.py`
4. Add data to YAML configuration

## Troubleshooting

### Database is locked
- Close all connections before re-initializing
- Use `session.close()` when done

### YAML syntax errors
- Use YAML validator (yamllint)
- Check indentation (use spaces, not tabs)
- Quote special characters in strings

### Import fails for an airport
- Check YAML has all required fields
- Verify data types (numbers vs strings)
- Check foreign key constraints

### Queries return None
- Verify ICAO code is uppercase
- Check database has been initialized
- Ensure session is active

## References

- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [YAML Specification](https://yaml.org/spec/)
- [NATS UK AIP](https://www.aurora.nats.co.uk/)
- [OurAirports Data](https://ourairports.com/)
- [X-Plane Data Formats](https://developer.x-plane.com/)

## License

Data included is for flight simulation use only. Always verify with official sources for real-world aviation operations.
