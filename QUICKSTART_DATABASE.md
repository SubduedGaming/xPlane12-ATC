# Airport Database - Quick Start Guide

## Installation & Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

This installs:
- SQLAlchemy (database ORM)
- PyYAML (YAML parsing)
- Other project dependencies

### 2. Initialize Database

```bash
python scripts/init_database.py
```

This will:
- Create `data/airports.db`
- Import all airport YAML files from `data/airports/`
- Populate the database with runway, taxiway, frequency, and procedure data

**Output:**
```
Creating database: data/airports.db
Database created successfully.

Found 1 airport configuration files.

Loading data/airports/EGLL.yaml...
  - Created airport: EGLL - London Heathrow Airport
  - Added 4 runways
  - Added 14 taxiways
  - Added 14 frequencies
  - Added 10 procedures
  - Successfully imported EGLL

============================================================
Database Initialization Summary
============================================================
Total airports processed: 1
Successfully imported: 1
Failed: 0
Database location: /path/to/data/airports.db
============================================================
```

### 3. Verify Installation

```bash
python scripts/test_database_structure.py
```

## Basic Usage

### Simple Query Example

```python
from database.models import create_database, get_session
from database.airport_data import AirportDataManager

# Connect to database
engine = create_database("data/airports.db")
session = get_session(engine)
manager = AirportDataManager(session)

# Get airport info
airport = manager.get_airport_by_icao("EGLL")
print(f"{airport.icao} - {airport.name}")

# Get runways
runways = manager.get_runways("EGLL")
for runway in runways:
    print(f"Runway {runway.designation}: {runway.length_ft}ft")

# Get frequencies
tower_freq = manager.get_tower_frequency("EGLL")
print(f"Tower: {tower_freq} MHz")

session.close()
```

### Run Full Examples

```bash
python scripts/example_usage.py
```

This demonstrates:
- Airport queries
- Runway information
- Radio frequencies
- Taxiway routes
- Procedures (SIDs/STARs)
- ATC integration examples

## Current Data

### London Heathrow (EGLL)

**Runways:**
- 09L/27R: 12,799 ft - ILS Cat III (110.30 MHz)
- 09R/27L: 12,008 ft - ILS Cat III (109.50 MHz)

**Frequencies:**
- Tower: 118.500, 118.700, 124.475 MHz
- Ground: 121.905, 121.705, 121.855 MHz (GMC 1-3)
- ATIS: 128.075 (Arrival), 121.850 (Departure) MHz
- Approach: 119.725, 120.400, 121.500, 127.525, 134.975 MHz
- Clearance: 121.975 MHz

**Taxiways:**
- 2 main perimeter taxiways (A, B)
- 12 rapid exit taxiways
- Full centerline lighting and stop bars

**Procedures:**
- 6 SIDs (BOGNA1G, MAXIT1G, CPT4E, WOBUN3G, UMLAT1G, BPK7G)
- 4 STARs (BIGGIN1E, OCKHAM1E, LAMBOURNE1E, BOVINGDON1E)

## Adding More Airports

### Step 1: Create YAML File

Create `data/airports/KJFK.yaml`:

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
    precision_approach: true

frequencies:
  - type: TOWER
    frequency: 123.90
    callsign: Kennedy Tower

  - type: GROUND
    frequency: 121.90
    callsign: Kennedy Ground

  # Add more frequencies...

# Add taxiways, procedures...
```

### Step 2: Re-initialize Database

```bash
python scripts/init_database.py --force
```

### Step 3: Verify

```python
manager.get_airport_by_icao("KJFK")
```

## Common Queries

### Get Airport Info
```python
airport = manager.get_airport_by_icao("EGLL")
coords = manager.get_airport_coordinates("EGLL")  # (lat, lon, elevation)
```

### Get Runways
```python
all_runways = manager.get_runways("EGLL")
runway_09L = manager.get_runway_by_designation("EGLL", "09L")
reciprocal = manager.get_reciprocal_runway("EGLL", "09L")  # Gets 27R
ils_runways = manager.get_ils_runways("EGLL")
```

### Get Frequencies
```python
tower = manager.get_tower_frequency("EGLL")
ground = manager.get_ground_frequency("EGLL")
atis = manager.get_atis_frequency("EGLL")
all_freqs = manager.get_all_frequencies_dict("EGLL")
```

### Get Procedures
```python
sids = manager.get_sids("EGLL", runway="27R")
stars = manager.get_stars("EGLL")
all_procedures = manager.get_procedures("EGLL")
```

### Get Taxiways
```python
taxiways = manager.get_taxiways("EGLL")
route = manager.get_taxiway_routes("EGLL", from_point="27R", to_point="Terminal 5")
```

### Get Complete Data
```python
data = manager.get_airport_complete_data("EGLL")
# Returns dict with airport, runways, taxiways, frequencies, procedures
```

## Integration with ATC System

### Example: Generate Taxi Clearance

```python
def generate_taxi_clearance(icao, from_runway, to_terminal):
    manager = AirportDataManager(session)

    # Get ground frequency
    ground_freq = manager.get_ground_frequency(icao)

    # Get taxi route
    routes = manager.get_taxiway_routes(icao, from_runway, to_terminal)
    taxiway_names = [r.name for r in routes]

    # Generate clearance
    clearance = f"Taxi to {to_terminal} via {', '.join(taxiway_names)}. "
    clearance += f"Contact Ground on {ground_freq}."

    return clearance
```

### Example: Get Active Runway

```python
def get_active_runway(icao, wind_direction):
    manager = AirportDataManager(session)

    # Get runways aligned with wind
    active_runways = manager.get_active_runways(icao, wind_direction)

    if active_runways:
        runway = active_runways[0]
        return {
            "designation": runway.designation,
            "ils_frequency": runway.ils_frequency,
            "heading": runway.heading
        }
```

## File Structure

```
xPlane12-ATC/
├── src/database/
│   ├── models.py              # Database schema (Airport, Runway, etc.)
│   └── airport_data.py        # Query functions (AirportDataManager)
├── data/
│   ├── airports/
│   │   ├── EGLL.yaml          # London Heathrow data
│   │   └── README.md          # Airport data guide
│   └── airports.db            # SQLite database (generated)
├── scripts/
│   ├── init_database.py       # Database initialization
│   ├── test_database_structure.py  # Validation
│   └── example_usage.py       # Usage examples
└── docs/
    └── DATABASE.md            # Full documentation
```

## Data Sources

Always use official and verified sources:

1. **Official AIPs**: NATS (UK), FAA (USA), EUROCONTROL (Europe)
2. **Aviation Databases**: OurAirports, SkyVector, AirNav
3. **Flight Sim Data**: Navigraph (most accurate), X-Plane data

## Troubleshooting

### "ModuleNotFoundError: No module named 'sqlalchemy'"
```bash
pip install -r requirements.txt
```

### "Database not found"
```bash
python scripts/init_database.py
```

### "YAML syntax error"
- Use a YAML validator
- Check indentation (spaces, not tabs)
- Ensure quotes around special characters

### Query returns None
- Verify ICAO code is uppercase
- Check database is initialized
- Ensure airport exists in database

## Next Steps

1. **Add more airports**: Create YAML files for your favorite airports
2. **Customize queries**: Modify `airport_data.py` for your needs
3. **Integrate with ATC**: Use queries in your ATC logic
4. **Extend schema**: Add new fields/tables as needed

## Full Documentation

See `docs/DATABASE.md` for comprehensive documentation including:
- Detailed schema description
- All query functions
- Extension guide
- Performance considerations
- Reference links

## Support

Run the validation script if you encounter issues:
```bash
python scripts/test_database_structure.py
```

Check example usage for working code:
```bash
python scripts/example_usage.py
```

---

**Ready to use!** The database system is production-ready and easy to extend.
