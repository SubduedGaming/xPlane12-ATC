#!/usr/bin/env python3
"""
Example usage script for the airport database system.

This script demonstrates how to query airport data and use it
in the X-Plane 12 ATC system.
"""

import sys
from pathlib import Path

# Add src directory to Python path
script_dir = Path(__file__).parent
project_root = script_dir.parent
sys.path.insert(0, str(project_root / "src"))

from database.models import create_database, get_session
from database.airport_data import AirportDataManager


def print_section(title):
    """Print a formatted section header."""
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)


def example_basic_queries():
    """Demonstrate basic airport queries."""
    print_section("Example 1: Basic Airport Queries")

    # Connect to database
    db_path = project_root / "data" / "airports.db"
    if not db_path.exists():
        print(f"\nERROR: Database not found at {db_path}")
        print("Please run: python scripts/init_database.py")
        return

    engine = create_database(str(db_path), echo=False)
    session = get_session(engine)
    manager = AirportDataManager(session)

    # Get airport by ICAO
    airport = manager.get_airport_by_icao("EGLL")
    if airport:
        print(f"\nAirport: {airport.icao} - {airport.name}")
        print(f"Location: {airport.city}, {airport.country}")
        print(f"Coordinates: {airport.latitude}°N, {airport.longitude}°W")
        print(f"Elevation: {airport.elevation_ft} ft")
        print(f"Timezone: {airport.timezone}")
    else:
        print("\nAirport not found!")

    session.close()


def example_runway_queries():
    """Demonstrate runway queries."""
    print_section("Example 2: Runway Information")

    db_path = project_root / "data" / "airports.db"
    engine = create_database(str(db_path), echo=False)
    session = get_session(engine)
    manager = AirportDataManager(session)

    # Get all runways
    runways = manager.get_runways("EGLL")
    print(f"\nLondon Heathrow has {len(runways)} runways:\n")

    for runway in runways:
        print(f"Runway {runway.designation}:")
        print(f"  Length: {runway.length_ft:,} ft ({runway.width_ft} ft wide)")
        print(f"  Heading: {runway.heading}° magnetic")
        print(f"  Surface: {runway.surface_type}")

        if runway.has_ils:
            print(f"  ILS: {runway.ils_identifier} - {runway.ils_frequency} MHz ({runway.ils_category})")
        else:
            print(f"  ILS: Not available")

        # Get reciprocal
        recip = manager.get_reciprocal_runway("EGLL", runway.designation)
        if recip:
            print(f"  Reciprocal: {recip.designation}")

        print()

    session.close()


def example_frequency_queries():
    """Demonstrate frequency queries."""
    print_section("Example 3: Radio Frequencies")

    db_path = project_root / "data" / "airports.db"
    engine = create_database(str(db_path), echo=False)
    session = get_session(engine)
    manager = AirportDataManager(session)

    # Get all frequencies organized by type
    frequencies = manager.get_all_frequencies_dict("EGLL")

    print("\nLondon Heathrow Radio Frequencies:\n")

    for freq_type, freqs in sorted(frequencies.items()):
        print(f"{freq_type}:")
        for freq in freqs:
            designation = f" ({freq['designation']})" if freq['designation'] else ""
            print(f"  {freq['frequency']:>7.3f} MHz - {freq['callsign']}{designation}")
        print()

    # Get specific frequencies
    print("\nQuick Access:")
    tower = manager.get_tower_frequency("EGLL")
    ground = manager.get_ground_frequency("EGLL")
    atis = manager.get_atis_frequency("EGLL")

    print(f"  Tower: {tower} MHz")
    print(f"  Ground: {ground} MHz")
    print(f"  ATIS: {atis} MHz")

    session.close()


def example_taxiway_queries():
    """Demonstrate taxiway queries."""
    print_section("Example 4: Taxiway Information")

    db_path = project_root / "data" / "airports.db"
    engine = create_database(str(db_path), echo=False)
    session = get_session(engine)
    manager = AirportDataManager(session)

    # Get all taxiways
    taxiways = manager.get_taxiways("EGLL")
    print(f"\nLondon Heathrow has {len(taxiways)} defined taxiway segments\n")

    # Group by type
    main_taxiways = [t for t in taxiways if t.type == "MAIN"]
    rapid_exits = [t for t in taxiways if t.type == "RAPID_EXIT"]

    print(f"Main Taxiways ({len(main_taxiways)}):")
    for twy in main_taxiways:
        print(f"  {twy.name}: {twy.route_description}")

    print(f"\nRapid Exit Taxiways ({len(rapid_exits)}):")
    for twy in rapid_exits:
        print(f"  {twy.name}: {twy.connects_from} → {twy.connects_to}")

    # Get routes between points
    print("\nExample taxi route from 27R to Terminal:")
    routes = manager.get_taxiway_routes("EGLL", "27R", "Terminal")
    if routes:
        for route in routes:
            print(f"  Via {route.name}: {route.route_description}")

    session.close()


def example_procedure_queries():
    """Demonstrate procedure queries."""
    print_section("Example 5: Procedures (SIDs/STARs)")

    db_path = project_root / "data" / "airports.db"
    engine = create_database(str(db_path), echo=False)
    session = get_session(engine)
    manager = AirportDataManager(session)

    # Get SIDs
    sids = manager.get_sids("EGLL")
    print(f"\nStandard Instrument Departures (SIDs): {len(sids)}\n")
    for sid in sids:
        runway_text = f"Runway {sid.runway}" if sid.runway else "All runways"
        print(f"  {sid.name} ({runway_text})")
        if sid.description:
            print(f"    {sid.description}")

    # Get STARs
    stars = manager.get_stars("EGLL")
    print(f"\nStandard Terminal Arrivals (STARs): {len(stars)}\n")
    for star in stars:
        runway_text = f"Runway {star.runway}" if star.runway else "All runways"
        print(f"  {star.name} ({runway_text})")
        if star.description:
            print(f"    {star.description}")

    # Get procedures for specific runway
    print("\nSIDs for Runway 27R:")
    sids_27r = manager.get_sids("EGLL", runway="27R")
    for sid in sids_27r:
        print(f"  - {sid.name}")

    session.close()


def example_complete_data():
    """Demonstrate getting complete airport data."""
    print_section("Example 6: Complete Airport Data")

    db_path = project_root / "data" / "airports.db"
    engine = create_database(str(db_path), echo=False)
    session = get_session(engine)
    manager = AirportDataManager(session)

    # Get complete data
    data = manager.get_airport_complete_data("EGLL")

    if data:
        print(f"\nComplete data for {data['airport']['icao']}:\n")
        print(f"  Airport: {data['airport']['name']}")
        print(f"  Runways: {len(data['runways'])}")
        print(f"  Taxiways: {len(data['taxiways'])}")
        print(f"  Frequency Types: {len(data['frequencies'])}")
        print(f"  SIDs: {len(data['procedures']['SID'])}")
        print(f"  STARs: {len(data['procedures']['STAR'])}")

        # This data structure can be used for:
        # - Generating ATC instructions
        # - Validating pilot requests
        # - Providing airport information
        # - Integration with AI systems

    session.close()


def example_atc_integration():
    """Demonstrate ATC system integration."""
    print_section("Example 7: ATC System Integration")

    db_path = project_root / "data" / "airports.db"
    engine = create_database(str(db_path), echo=False)
    session = get_session(engine)
    manager = AirportDataManager(session)

    print("\nSimulating ATC clearance generation...\n")

    # Get airport data
    airport = manager.get_airport_by_icao("EGLL")
    tower_freq = manager.get_tower_frequency("EGLL")
    ground_freq = manager.get_ground_frequency("EGLL")

    # Simulate departure clearance
    print("Example Departure Clearance:")
    print("-" * 60)
    print(f"British Airways 123, {airport.name} Delivery,")
    print(f"Cleared to New York JFK via the CPT4E departure,")
    print(f"Runway 27R, climb initially to 6000 feet.")
    print(f"Squawk 2341.")
    print(f"Departure frequency is {tower_freq} MHz.")
    print(f"When ready to taxi, contact Ground on {ground_freq}.")
    print("-" * 60)

    # Get runway for landing
    runway = manager.get_runway_by_designation("EGLL", "27R")

    # Simulate approach clearance
    print("\nExample Approach Clearance:")
    print("-" * 60)
    print(f"Virgin Atlantic 456, {airport.name} Approach,")
    print(f"Descend to 3000 feet, expect ILS Runway {runway.designation}.")
    print(f"ILS frequency {runway.ils_frequency} MHz, identifier {runway.ils_identifier}.")
    print(f"QNH 1013, report established on the localizer.")
    print("-" * 60)

    # Get taxiway routing
    print("\nExample Taxi Instruction:")
    print("-" * 60)
    routes = manager.get_taxiway_routes("EGLL", "27R", "Terminal")
    if routes:
        taxiway_names = [r.name for r in routes[:3]]  # First 3 routes
        print(f"American 789, vacate runway via {routes[0].name},")
        print(f"Taxi to stand via taxiway {', '.join(taxiway_names[:2])}.")
        print(f"Contact Ground on {ground_freq}.")
    print("-" * 60)

    session.close()


def main():
    """Run all examples."""
    print("\n" + "=" * 70)
    print("  AIRPORT DATABASE SYSTEM - USAGE EXAMPLES")
    print("  X-Plane 12 ATC System")
    print("=" * 70)

    try:
        example_basic_queries()
        example_runway_queries()
        example_frequency_queries()
        example_taxiway_queries()
        example_procedure_queries()
        example_complete_data()
        example_atc_integration()

        print("\n" + "=" * 70)
        print("  All examples completed successfully!")
        print("=" * 70)
        print("\nNext steps:")
        print("  1. Integrate these queries into your ATC system")
        print("  2. Add more airports by creating YAML files")
        print("  3. Customize query functions for your needs")
        print("=" * 70 + "\n")

    except Exception as e:
        print(f"\nERROR: {e}")
        print("\nMake sure you have:")
        print("  1. Installed dependencies: pip install -r requirements.txt")
        print("  2. Initialized database: python scripts/init_database.py")
        sys.exit(1)


if __name__ == "__main__":
    main()
