#!/usr/bin/env python3
"""
Database initialization script for the X-Plane 12 ATC system.

This script:
1. Creates the SQLite database and all tables
2. Loads airport data from YAML configuration files
3. Populates the database with airport information

Usage:
    python scripts/init_database.py [--db-path PATH] [--airports-dir PATH]
"""

import argparse
import os
import sys
from pathlib import Path

import yaml

# Add src directory to Python path
script_dir = Path(__file__).parent
project_root = script_dir.parent
sys.path.insert(0, str(project_root / "src"))

from database.models import (
    Airport,
    Frequency,
    Procedure,
    Runway,
    Taxiway,
    create_database,
    get_session,
)


def load_yaml_file(yaml_path: str) -> dict:
    """Load and parse a YAML file.

    Args:
        yaml_path: Path to the YAML file

    Returns:
        Parsed YAML data as dictionary
    """
    with open(yaml_path, "r") as f:
        return yaml.safe_load(f)


def create_airport_from_yaml(session, yaml_data: dict) -> Airport:
    """Create an Airport object from YAML data.

    Args:
        session: SQLAlchemy session
        yaml_data: Parsed YAML data

    Returns:
        Airport object (not yet committed)
    """
    airport_data = yaml_data["airport"]

    airport = Airport(
        icao=airport_data["icao"],
        iata=airport_data.get("iata"),
        name=airport_data["name"],
        latitude=airport_data["latitude"],
        longitude=airport_data["longitude"],
        elevation_ft=airport_data["elevation_ft"],
        city=airport_data.get("city"),
        country=airport_data.get("country"),
        timezone=airport_data.get("timezone"),
    )

    return airport


def create_runways_from_yaml(airport: Airport, yaml_data: dict) -> list:
    """Create Runway objects from YAML data.

    Args:
        airport: Airport object
        yaml_data: Parsed YAML data

    Returns:
        List of Runway objects (not yet committed)
    """
    runways = []

    for rwy_data in yaml_data.get("runways", []):
        runway = Runway(
            airport=airport,
            designation=rwy_data["designation"],
            length_ft=rwy_data["length_ft"],
            width_ft=rwy_data.get("width_ft"),
            heading=rwy_data["heading"],
            latitude=rwy_data.get("latitude"),
            longitude=rwy_data.get("longitude"),
            elevation_ft=rwy_data.get("elevation_ft"),
            surface_type=rwy_data.get("surface_type"),
            has_ils=rwy_data.get("has_ils", False),
            ils_identifier=rwy_data.get("ils_identifier"),
            ils_frequency=rwy_data.get("ils_frequency"),
            ils_category=rwy_data.get("ils_category"),
            precision_approach=rwy_data.get("precision_approach", False),
            notes=rwy_data.get("notes"),
        )
        runways.append(runway)

    return runways


def create_taxiways_from_yaml(airport: Airport, yaml_data: dict) -> list:
    """Create Taxiway objects from YAML data.

    Args:
        airport: Airport object
        yaml_data: Parsed YAML data

    Returns:
        List of Taxiway objects (not yet committed)
    """
    taxiways = []

    for twy_data in yaml_data.get("taxiways", []):
        taxiway = Taxiway(
            airport=airport,
            name=twy_data["name"],
            type=twy_data.get("type"),
            connects_from=twy_data.get("connects_from"),
            connects_to=twy_data.get("connects_to"),
            route_description=twy_data.get("route_description"),
            has_centerline_lights=twy_data.get("has_centerline_lights", False),
            has_edge_lights=twy_data.get("has_edge_lights", False),
            has_stop_bars=twy_data.get("has_stop_bars", False),
            width_ft=twy_data.get("width_ft"),
            notes=twy_data.get("notes"),
        )
        taxiways.append(taxiway)

    return taxiways


def create_frequencies_from_yaml(airport: Airport, yaml_data: dict) -> list:
    """Create Frequency objects from YAML data.

    Args:
        airport: Airport object
        yaml_data: Parsed YAML data

    Returns:
        List of Frequency objects (not yet committed)
    """
    frequencies = []

    for freq_data in yaml_data.get("frequencies", []):
        frequency = Frequency(
            airport=airport,
            type=freq_data["type"],
            frequency=freq_data["frequency"],
            callsign=freq_data.get("callsign"),
            designation=freq_data.get("designation"),
            coverage_area=freq_data.get("coverage_area"),
            notes=freq_data.get("notes"),
        )
        frequencies.append(frequency)

    return frequencies


def create_procedures_from_yaml(airport: Airport, yaml_data: dict) -> list:
    """Create Procedure objects from YAML data.

    Args:
        airport: Airport object
        yaml_data: Parsed YAML data

    Returns:
        List of Procedure objects (not yet committed)
    """
    procedures = []

    for proc_data in yaml_data.get("procedures", []):
        procedure = Procedure(
            airport=airport,
            type=proc_data["type"],
            name=proc_data["name"],
            runway=proc_data.get("runway"),
            description=proc_data.get("description"),
            initial_waypoint=proc_data.get("initial_waypoint"),
            final_waypoint=proc_data.get("final_waypoint"),
            transitions=proc_data.get("transitions"),
            notes=proc_data.get("notes"),
        )
        procedures.append(procedure)

    return procedures


def import_airport(session, yaml_path: str) -> bool:
    """Import a complete airport from a YAML file.

    Args:
        session: SQLAlchemy session
        yaml_path: Path to the airport YAML file

    Returns:
        True if successful, False otherwise
    """
    try:
        print(f"Loading {yaml_path}...")
        yaml_data = load_yaml_file(yaml_path)

        # Create airport
        airport = create_airport_from_yaml(session, yaml_data)
        session.add(airport)
        print(f"  - Created airport: {airport.icao} - {airport.name}")

        # Create runways
        runways = create_runways_from_yaml(airport, yaml_data)
        session.add_all(runways)
        print(f"  - Added {len(runways)} runways")

        # Create taxiways
        taxiways = create_taxiways_from_yaml(airport, yaml_data)
        session.add_all(taxiways)
        print(f"  - Added {len(taxiways)} taxiways")

        # Create frequencies
        frequencies = create_frequencies_from_yaml(airport, yaml_data)
        session.add_all(frequencies)
        print(f"  - Added {len(frequencies)} frequencies")

        # Create procedures
        procedures = create_procedures_from_yaml(airport, yaml_data)
        session.add_all(procedures)
        print(f"  - Added {len(procedures)} procedures")

        # Commit all changes
        session.commit()
        print(f"  - Successfully imported {airport.icao}\n")
        return True

    except Exception as e:
        print(f"  - ERROR: Failed to import airport: {e}\n")
        session.rollback()
        return False


def init_database(db_path: str, airports_dir: str, force: bool = False):
    """Initialize the database and import all airports.

    Args:
        db_path: Path to the SQLite database file
        airports_dir: Directory containing airport YAML files
        force: If True, delete existing database before creating
    """
    # Check if database already exists
    if os.path.exists(db_path):
        if force:
            print(f"Removing existing database: {db_path}")
            os.remove(db_path)
        else:
            response = input(f"Database {db_path} already exists. Overwrite? (y/n): ")
            if response.lower() != "y":
                print("Aborted.")
                return
            os.remove(db_path)

    # Create database
    print(f"Creating database: {db_path}")
    engine = create_database(db_path)
    session = get_session(engine)

    print("Database created successfully.\n")

    # Import all airport YAML files
    airports_path = Path(airports_dir)
    yaml_files = list(airports_path.glob("*.yaml")) + list(airports_path.glob("*.yml"))

    if not yaml_files:
        print(f"No YAML files found in {airports_dir}")
        return

    print(f"Found {len(yaml_files)} airport configuration files.\n")

    success_count = 0
    fail_count = 0

    for yaml_file in sorted(yaml_files):
        if import_airport(session, str(yaml_file)):
            success_count += 1
        else:
            fail_count += 1

    # Print summary
    print("=" * 60)
    print("Database Initialization Summary")
    print("=" * 60)
    print(f"Total airports processed: {success_count + fail_count}")
    print(f"Successfully imported: {success_count}")
    print(f"Failed: {fail_count}")
    print(f"Database location: {os.path.abspath(db_path)}")
    print("=" * 60)

    session.close()


def main():
    """Main entry point for the script."""
    parser = argparse.ArgumentParser(
        description="Initialize the airport database for X-Plane 12 ATC system"
    )
    parser.add_argument(
        "--db-path",
        default="data/airports.db",
        help="Path to the SQLite database file (default: data/airports.db)",
    )
    parser.add_argument(
        "--airports-dir",
        default="data/airports",
        help="Directory containing airport YAML files (default: data/airports)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force overwrite existing database without prompting",
    )

    args = parser.parse_args()

    # Convert to absolute paths
    db_path = os.path.abspath(args.db_path)
    airports_dir = os.path.abspath(args.airports_dir)

    # Ensure data directory exists
    os.makedirs(os.path.dirname(db_path), exist_ok=True)

    # Check if airports directory exists
    if not os.path.exists(airports_dir):
        print(f"ERROR: Airports directory not found: {airports_dir}")
        sys.exit(1)

    # Initialize database
    init_database(db_path, airports_dir, args.force)


if __name__ == "__main__":
    main()
