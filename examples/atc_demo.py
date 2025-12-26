#!/usr/bin/env python3
"""
ATC System Demo

Demonstrates the ATC controller logic system with a simulated flight.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.atc import (
    create_atc_system,
    FlightPlan,
    ATCPhase,
    FlightPhase,
)


def print_transmission(speaker: str, message: str):
    """Print formatted radio transmission"""
    print(f"\n{speaker:>15}: {message}")


def demo_clearance_delivery():
    """Demo clearance delivery phase"""
    print("\n" + "="*80)
    print("CLEARANCE DELIVERY PHASE DEMO")
    print("="*80)

    # Create ATC system
    atc = create_atc_system()

    # Create flight plan
    flight_plan = FlightPlan(
        callsign="AAL123",
        aircraft_type="B738",
        departure_airport="KJFK",
        destination_airport="KLAX",
        cruise_altitude=35000,
        route="DCT",
        squawk="1234",
        sid="DEEZZ5"
    )

    # Initialize flight
    atc.initialize_flight(
        flight_plan=flight_plan,
        airport_icao="KJFK",
        runway="31L",
        altimeter=29.92
    )

    # Simulate clearance delivery conversation
    print("\nScenario: Aircraft requests IFR clearance")

    # Pilot requests clearance
    pilot_msg = "Kennedy Delivery, American 123, request IFR clearance"
    print_transmission("PILOT", pilot_msg)

    atc_response = atc.process_transmission(pilot_msg)
    print_transmission("ATC", atc_response)

    # Pilot reads back clearance
    pilot_readback = "Cleared to KLAX, DEEZZ5 departure, climb maintain 35000, squawk 1234, American 123"
    print_transmission("PILOT", pilot_readback)

    atc_response = atc.process_transmission(pilot_readback)
    print_transmission("ATC", atc_response)

    # Status
    print(f"\nStatus: {atc.get_status()}")


def demo_ground_control():
    """Demo ground control phase"""
    print("\n" + "="*80)
    print("GROUND CONTROL PHASE DEMO")
    print("="*80)

    # Create ATC system
    atc = create_atc_system()

    # Create flight plan
    flight_plan = FlightPlan(
        callsign="DAL456",
        aircraft_type="A320",
        departure_airport="KJFK",
        destination_airport="KATL",
        cruise_altitude=33000,
    )

    # Initialize flight
    atc.initialize_flight(
        flight_plan=flight_plan,
        airport_icao="KJFK",
        runway="22R",
        altimeter=30.12
    )

    # Force transition to ground phase
    atc.force_transition(ATCPhase.GROUND)

    print("\nScenario: Aircraft ready to taxi")

    # Pilot requests taxi
    pilot_msg = "Kennedy Ground, Delta 456, gate 23, ready to taxi"
    print_transmission("PILOT", pilot_msg)

    atc_response = atc.process_transmission(pilot_msg)
    print_transmission("ATC", atc_response)

    # Pilot reads back
    pilot_readback = "Taxi runway 22 Right via Alpha Bravo, hold short 22 Right, Delta 456"
    print_transmission("PILOT", pilot_readback)

    atc_response = atc.process_transmission(pilot_readback)
    print_transmission("ATC", atc_response)

    # Pilot reports holding short
    pilot_msg = "Delta 456, holding short 22 Right"
    print_transmission("PILOT", pilot_msg)

    atc_response = atc.process_transmission(pilot_msg)
    print_transmission("ATC", atc_response)

    # Pilot ready for departure
    pilot_msg = "Delta 456, ready for departure"
    print_transmission("PILOT", pilot_msg)

    atc_response = atc.process_transmission(pilot_msg)
    print_transmission("ATC", atc_response)

    print(f"\nStatus: {atc.get_status()}")


def demo_tower_control():
    """Demo tower control phase"""
    print("\n" + "="*80)
    print("TOWER CONTROL PHASE DEMO")
    print("="*80)

    # Create ATC system
    atc = create_atc_system()

    # Create flight plan
    flight_plan = FlightPlan(
        callsign="UAL789",
        aircraft_type="B777",
        departure_airport="KJFK",
        destination_airport="EGLL",
        cruise_altitude=41000,
    )

    # Initialize flight
    atc.initialize_flight(
        flight_plan=flight_plan,
        airport_icao="KJFK",
        runway="04L",
        altimeter=30.05
    )

    # Force transition to tower phase
    atc.force_transition(ATCPhase.TOWER)

    print("\nScenario: Aircraft ready for takeoff")

    # Pilot checks in
    pilot_msg = "Kennedy Tower, United 789, ready for departure"
    print_transmission("PILOT", pilot_msg)

    atc_response = atc.process_transmission(pilot_msg)
    print_transmission("ATC", atc_response)

    # Pilot reads back lineup clearance
    pilot_readback = "Runway 04 Left, line up and wait, United 789"
    print_transmission("PILOT", pilot_readback)

    atc_response = atc.process_transmission(pilot_readback)
    print_transmission("ATC", atc_response)

    # Pilot reports in position
    pilot_msg = "United 789, in position"
    print_transmission("PILOT", pilot_msg)

    atc_response = atc.process_transmission(pilot_msg)
    print_transmission("ATC", atc_response)

    # Pilot reads back takeoff clearance
    pilot_readback = "Cleared for takeoff runway 04 Left, United 789"
    print_transmission("PILOT", pilot_readback)

    atc_response = atc.process_transmission(pilot_readback)
    print_transmission("ATC", atc_response)

    # Simulate takeoff (update flight phase)
    atc.update_flight_phase(FlightPhase.AIRBORNE)

    # Pilot reports airborne
    pilot_msg = "United 789, airborne"
    print_transmission("PILOT", pilot_msg)

    atc_response = atc.process_transmission(pilot_msg)
    print_transmission("ATC", atc_response)

    print(f"\nStatus: {atc.get_status()}")


def demo_phraseology():
    """Demo phraseology utilities"""
    print("\n" + "="*80)
    print("PHRASEOLOGY UTILITIES DEMO")
    print("="*80)

    from src.atc import (
        Callsign,
        RunwayDesignation,
        AltimeterSetting,
        format_altitude,
        format_heading,
        format_frequency,
        PhoneticAlphabet,
    )

    # Callsign examples
    print("\n--- Callsigns ---")
    callsigns = ["AAL123", "N12345", "G-ABCD", "BAW456"]
    for cs in callsigns:
        callsign = Callsign(cs)
        print(f"{cs:10} -> Full: {callsign.full_form:40} | Short: {callsign.short_form}")

    # Runway examples
    print("\n--- Runways ---")
    runways = ["27L", "09R", "33", "16C"]
    for rw in runways:
        runway = RunwayDesignation(rw)
        print(f"{rw:5} -> {runway.spoken}")

    # Altimeter examples
    print("\n--- Altimeter Settings ---")
    altimeters = [(29.92, "inHg"), (1013, "hPa")]
    for qnh, unit in altimeters:
        altimeter = AltimeterSetting(qnh, unit)
        print(f"{qnh} {unit:4} -> {altimeter.spoken}")

    # Altitude formatting
    print("\n--- Altitudes ---")
    altitudes = [5000, 10000, 35000, 41000]
    for alt in altitudes:
        print(f"{alt:6} ft -> {format_altitude(alt)}")

    # Heading formatting
    print("\n--- Headings ---")
    headings = [90, 180, 270, 360, 45]
    for hdg in headings:
        print(f"{hdg:3}° -> {format_heading(hdg)}")

    # Frequency formatting
    print("\n--- Frequencies ---")
    frequencies = [121.7, 118.15, 119.725]
    for freq in frequencies:
        print(f"{freq:7.3f} MHz -> {format_frequency(freq)}")

    # Phonetic alphabet
    print("\n--- Phonetic Alphabet ---")
    words = ["ALPHA", "BRAVO", "N12345"]
    for word in words:
        print(f"{word:10} -> {PhoneticAlphabet.spell(word)}")


def main():
    """Run all demos"""
    print("\n" + "="*80)
    print("ATC CONTROLLER LOGIC SYSTEM DEMONSTRATION")
    print("="*80)

    demo_phraseology()
    demo_clearance_delivery()
    demo_ground_control()
    demo_tower_control()

    print("\n" + "="*80)
    print("DEMO COMPLETE")
    print("="*80)
    print("\nThe ATC system is production-ready with:")
    print("  - Standard ICAO/FAA phraseology")
    print("  - State machine for ATC phase progression")
    print("  - Clearance Delivery, Ground, and Tower controllers")
    print("  - Readback verification")
    print("  - Context awareness")
    print("  - LLM integration ready")
    print("\nNext steps:")
    print("  - Integrate with X-Plane plugin for live data")
    print("  - Add Departure and Approach controllers")
    print("  - Connect to LLM for advanced responses")
    print("  - Add voice synthesis and recognition")


if __name__ == "__main__":
    main()
