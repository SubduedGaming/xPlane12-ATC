#!/usr/bin/env python3
"""
Test script to verify database structure and YAML loading.

This script validates the database schema and YAML configuration
without requiring database dependencies to be installed.
"""

import sys
from pathlib import Path

# Add src directory to Python path
script_dir = Path(__file__).parent
project_root = script_dir.parent
sys.path.insert(0, str(project_root / "src"))

print("=" * 60)
print("Database Structure Verification")
print("=" * 60)

# Test 1: Check if models.py is valid Python
print("\n1. Testing models.py syntax...")
try:
    with open(project_root / "src" / "database" / "models.py", "r") as f:
        code = f.read()
        compile(code, "models.py", "exec")
    print("   ✓ models.py has valid Python syntax")
except SyntaxError as e:
    print(f"   ✗ Syntax error in models.py: {e}")
    sys.exit(1)

# Test 2: Check if airport_data.py is valid Python
print("\n2. Testing airport_data.py syntax...")
try:
    with open(project_root / "src" / "database" / "airport_data.py", "r") as f:
        code = f.read()
        compile(code, "airport_data.py", "exec")
    print("   ✓ airport_data.py has valid Python syntax")
except SyntaxError as e:
    print(f"   ✗ Syntax error in airport_data.py: {e}")
    sys.exit(1)

# Test 3: Check if init_database.py is valid Python
print("\n3. Testing init_database.py syntax...")
try:
    with open(project_root / "scripts" / "init_database.py", "r") as f:
        code = f.read()
        compile(code, "init_database.py", "exec")
    print("   ✓ init_database.py has valid Python syntax")
except SyntaxError as e:
    print(f"   ✗ Syntax error in init_database.py: {e}")
    sys.exit(1)

# Test 4: Verify YAML files exist and are valid
print("\n4. Testing YAML configuration files...")
try:
    import yaml

    airports_dir = project_root / "data" / "airports"
    yaml_files = list(airports_dir.glob("*.yaml"))

    if not yaml_files:
        print("   ⚠ No YAML files found")
    else:
        print(f"   Found {len(yaml_files)} YAML files")

        for yaml_file in yaml_files:
            print(f"\n   Testing {yaml_file.name}...")
            with open(yaml_file, "r") as f:
                data = yaml.safe_load(f)

            # Validate required fields
            if "airport" not in data:
                print(f"   ✗ Missing 'airport' section")
                continue

            airport = data["airport"]
            required_fields = ["icao", "name", "latitude", "longitude", "elevation_ft"]
            missing = [f for f in required_fields if f not in airport]

            if missing:
                print(f"   ✗ Missing required fields: {missing}")
                continue

            print(f"   ✓ {airport['icao']} - {airport['name']}")
            print(f"      - Location: {airport['latitude']}, {airport['longitude']}")
            print(f"      - Elevation: {airport['elevation_ft']} ft")

            # Count resources
            runways = len(data.get("runways", []))
            taxiways = len(data.get("taxiways", []))
            frequencies = len(data.get("frequencies", []))
            procedures = len(data.get("procedures", []))

            print(f"      - Runways: {runways}")
            print(f"      - Taxiways: {taxiways}")
            print(f"      - Frequencies: {frequencies}")
            print(f"      - Procedures: {procedures}")

except ImportError:
    print("   ⚠ PyYAML not installed - cannot validate YAML files")
    print("   Install with: pip install pyyaml")
except Exception as e:
    print(f"   ✗ Error validating YAML: {e}")
    sys.exit(1)

# Test 5: Verify database schema structure
print("\n5. Verifying database schema structure...")
try:
    # Check for model classes
    models_file = project_root / "src" / "database" / "models.py"
    with open(models_file, "r") as f:
        content = f.read()

    expected_classes = [
        "class Airport(Base)",
        "class Runway(Base)",
        "class Taxiway(Base)",
        "class Frequency(Base)",
        "class Procedure(Base)",
    ]

    for class_def in expected_classes:
        if class_def in content:
            class_name = class_def.split("(")[0].replace("class ", "")
            print(f"   ✓ {class_name} model defined")
        else:
            print(f"   ✗ {class_def.split('(')[0].replace('class ', '')} model not found")

    # Check for utility functions
    if "def create_database" in content:
        print("   ✓ create_database() function defined")
    if "def get_session" in content:
        print("   ✓ get_session() function defined")

except Exception as e:
    print(f"   ✗ Error verifying schema: {e}")
    sys.exit(1)

# Test 6: Verify query functions
print("\n6. Verifying query functions...")
try:
    queries_file = project_root / "src" / "database" / "airport_data.py"
    with open(queries_file, "r") as f:
        content = f.read()

    expected_methods = [
        "get_airport_by_icao",
        "get_runways",
        "get_frequencies",
        "get_taxiways",
        "get_procedures",
        "get_airport_complete_data",
    ]

    for method in expected_methods:
        if f"def {method}" in content:
            print(f"   ✓ {method}() defined")
        else:
            print(f"   ✗ {method}() not found")

except Exception as e:
    print(f"   ✗ Error verifying queries: {e}")
    sys.exit(1)

print("\n" + "=" * 60)
print("Verification Complete!")
print("=" * 60)
print("\nNext steps:")
print("1. Install dependencies: pip install -r requirements.txt")
print("2. Initialize database: python scripts/init_database.py")
print("3. Test queries with your ATC system")
print("=" * 60)
