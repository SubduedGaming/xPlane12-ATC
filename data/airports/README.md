# Airport Configuration Files

This directory contains YAML configuration files for airports in the X-Plane 12 ATC system.

## Current Airports

- **EGLL** - London Heathrow Airport (United Kingdom)

## Adding New Airports

To add a new airport:

1. Create a new YAML file named `[ICAO].yaml` (e.g., `KJFK.yaml`)
2. Use the EGLL.yaml file as a template
3. Fill in accurate airport data from official sources
4. Run `python scripts/init_database.py --force` to rebuild the database

## YAML File Structure

```yaml
airport:
  icao: [4-letter code]
  iata: [3-letter code]
  name: [Full airport name]
  city: [City]
  country: [Country]
  latitude: [decimal degrees]
  longitude: [decimal degrees]
  elevation_ft: [feet]
  timezone: [timezone identifier]

runways:
  - designation: [e.g., 09L]
    length_ft: [feet]
    width_ft: [feet]
    heading: [magnetic degrees]
    surface_type: [ASPHALT/CONCRETE]
    has_ils: [true/false]
    ils_identifier: [e.g., I-AA]
    ils_frequency: [MHz]
    ils_category: [CAT-I/II/III]
    # ... more runways

taxiways:
  - name: [taxiway designation]
    type: [MAIN/RAPID_EXIT/APRON]
    connects_from: [origin]
    connects_to: [destination]
    route_description: [description]
    # ... more taxiways

frequencies:
  - type: [TOWER/GROUND/ATIS/APPROACH/CLEARANCE]
    frequency: [MHz]
    callsign: [radio callsign]
    designation: [optional designation]
    # ... more frequencies

procedures:
  - type: [SID/STAR/APPROACH]
    name: [procedure name]
    runway: [associated runway or ALL]
    description: [description]
    # ... more procedures
```

## Data Sources

Recommended sources for accurate airport data:

### Official Publications
- **NATS AIP** (UK): https://www.aurora.nats.co.uk/
- **FAA Charts** (USA): https://www.faa.gov/air_traffic/flight_info/aeronav/
- **Eurocontrol AIP** (Europe): https://www.ead.eurocontrol.int/

### Aviation Databases
- **OurAirports**: https://ourairports.com/
- **SkyVector**: https://skyvector.com/
- **AirNav**: https://www.airnav.com/

### Flight Simulation
- **Navigraph**: https://navigraph.com/ (paid, most accurate)
- **X-Plane Data**: Use X-Plane's built-in airport data
- **Little Navmap**: Free navigation tool with airport data

## Important Notes

1. **Accuracy**: Always verify data with current official publications. Frequencies and procedures can change.

2. **Currency**: Airport data should be updated regularly, especially:
   - Radio frequencies
   - SIDs/STARs
   - Runway closures/constructions
   - Taxiway changes

3. **Legal**: This data is for **flight simulation use only**. Do not use for real-world flight planning.

4. **Completeness**: Not all fields are required. Include what's relevant for ATC simulation:
   - Runways (essential)
   - Frequencies (essential)
   - Taxiways (recommended for ground operations)
   - Procedures (optional but recommended)

## Validation

Before adding a new airport, validate the YAML file:

```bash
# Test YAML syntax
python -c "import yaml; yaml.safe_load(open('data/airports/KJFK.yaml'))"

# Validate database structure
python scripts/test_database_structure.py

# Import and test
python scripts/init_database.py --force
python scripts/example_usage.py
```

## Priority Airports

Consider adding these high-traffic airports:

**United States:**
- KJFK - John F. Kennedy International
- KLAX - Los Angeles International
- KORD - Chicago O'Hare
- KATL - Atlanta Hartsfield-Jackson
- KSFO - San Francisco International

**Europe:**
- LFPG - Paris Charles de Gaulle
- EDDF - Frankfurt
- EHAM - Amsterdam Schiphol
- LEMD - Madrid-Barajas
- LIRF - Rome Fiumicino

**Asia:**
- RJTT - Tokyo Haneda
- VHHH - Hong Kong International
- WSSS - Singapore Changi
- ZBAA - Beijing Capital
- VIDP - Delhi Indira Gandhi

**Other Regions:**
- OMDB - Dubai International
- YSSY - Sydney Kingsford Smith
- FAOR - Johannesburg OR Tambo
- SBGR - São Paulo Guarulhos
- CYYZ - Toronto Pearson

## Contributing

When contributing airport data:

1. Use accurate, verified data
2. Include data sources in comments
3. Test with the database system
4. Document any assumptions or simplifications
5. Follow the YAML structure shown in EGLL.yaml

## Support

For issues or questions about airport configuration:

1. Check the main documentation: `docs/DATABASE.md`
2. Review example usage: `scripts/example_usage.py`
3. Validate with: `scripts/test_database_structure.py`
