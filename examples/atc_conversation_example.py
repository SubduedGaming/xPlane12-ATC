#!/usr/bin/env python3
"""
Realistic ATC Conversation Example

This example demonstrates a complete ATC interaction from startup to takeoff,
showing how to use the LLM integration for realistic communications.
"""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

import logging
from src.config import Config
from src.ai import (
    LLMClient,
    LLMMessage,
    ATCPosition,
    AirportContext,
    AircraftContext,
    WeatherContext,
    ATCContext,
    ATCPromptBuilder,
    ATCResponseFormatter,
)

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ATCConversation:
    """Simulates a complete ATC conversation"""

    def __init__(self, client: LLMClient):
        self.client = client
        self.builder = ATCPromptBuilder()
        self.formatter = ATCResponseFormatter()

    def get_atc_response(
        self,
        pilot_message: str,
        context: ATCContext
    ) -> str:
        """
        Get ATC response for pilot message

        Args:
            pilot_message: What the pilot said
            context: Current ATC context

        Returns:
            ATC response text
        """
        # Build prompts
        system_prompt = self.builder.build_system_prompt(context)
        user_prompt = self.builder.build_user_prompt(pilot_message, context)

        # Generate response
        messages = [
            LLMMessage(role="system", content=system_prompt),
            LLMMessage(role="user", content=user_prompt)
        ]

        response = self.client.generate(
            messages,
            temperature=0.7,
            max_tokens=200
        )

        # Format response
        formatted = self.formatter.format_response(
            response.content,
            context.aircraft.callsign,
            context.position
        )

        return formatted


def simulate_departure_sequence():
    """
    Simulate a complete departure sequence:
    1. Clearance Delivery - Get IFR clearance
    2. Ground Control - Taxi to runway
    3. Tower - Takeoff clearance
    """

    logger.info("=" * 70)
    logger.info("SIMULATING DEPARTURE SEQUENCE: N12345 at KJFK")
    logger.info("=" * 70)

    # Initialize
    config = Config()
    client = LLMClient(config)
    conversation = ATCConversation(client)

    # Common context
    airport = AirportContext(
        icao="KJFK",
        name="John F Kennedy International Airport",
        elevation=13,
        active_runways=["04L", "04R"],
        departure_runway="04L",
        arrival_runway="04R",
        traffic_pattern="left"
    )

    weather = WeatherContext(
        wind_direction=40,
        wind_speed=12,
        visibility=10.0,
        ceiling=5000,
        temperature=18,
        dewpoint=12,
        altimeter=29.92,
        weather_conditions="scattered clouds"
    )

    aircraft = AircraftContext(
        callsign="N12345",
        aircraft_type="C172",
        flight_rules="IFR",
        destination="KBOS"
    )

    # ========================================================================
    # PHASE 1: Clearance Delivery
    # ========================================================================
    logger.info("\n" + "-" * 70)
    logger.info("PHASE 1: CLEARANCE DELIVERY")
    logger.info("-" * 70)

    aircraft.position = "Ramp"
    aircraft.on_ground = True

    context = ATCContext(
        position=ATCPosition.CLEARANCE_DELIVERY,
        airport=airport,
        aircraft=aircraft,
        weather=weather,
        atis_code="Information Alpha"
    )

    pilot_msg = "JFK Clearance, N12345, Cessna 172, IFR to Boston, request clearance"
    logger.info(f"\nPILOT: {pilot_msg}")

    atc_response = conversation.get_atc_response(pilot_msg, context)
    logger.info(f"ATC:   {atc_response}")

    # Pilot readback
    logger.info(f"\nPILOT: Cleared to Boston via WENDI3, climb 5000, departure 120.4, squawk 1234, N12345")
    logger.info(f"ATC:   Readback correct, N12345")

    # ========================================================================
    # PHASE 2: Ground Control
    # ========================================================================
    logger.info("\n" + "-" * 70)
    logger.info("PHASE 2: GROUND CONTROL")
    logger.info("-" * 70)

    aircraft.position = "Gate 5"
    aircraft.squawk = "1234"

    context = ATCContext(
        position=ATCPosition.GROUND,
        airport=airport,
        aircraft=aircraft,
        weather=weather,
        atis_code="Information Alpha"
    )

    pilot_msg = "JFK Ground, N12345, ready to taxi with Alpha"
    logger.info(f"\nPILOT: {pilot_msg}")

    atc_response = conversation.get_atc_response(pilot_msg, context)
    logger.info(f"ATC:   {atc_response}")

    # Pilot readback
    logger.info(f"\nPILOT: Taxi Alpha, Bravo to runway 04L via taxiway Delta, hold short 04L, N12345")

    # Update position
    aircraft.position = "Taxiway Delta, approaching runway 04L"

    # ========================================================================
    # PHASE 3: Tower - First Contact
    # ========================================================================
    logger.info("\n" + "-" * 70)
    logger.info("PHASE 3: TOWER CONTROL")
    logger.info("-" * 70)

    aircraft.position = "Holding short runway 04L"

    context = ATCContext(
        position=ATCPosition.TOWER,
        airport=airport,
        aircraft=aircraft,
        weather=weather
    )

    pilot_msg = "JFK Tower, N12345, holding short runway 04L, ready for departure"
    logger.info(f"\nPILOT: {pilot_msg}")

    atc_response = conversation.get_atc_response(pilot_msg, context)
    logger.info(f"ATC:   {atc_response}")

    # Wait for lineup clearance
    if "line up and wait" in atc_response.lower():
        logger.info(f"\nPILOT: Line up and wait runway 04L, N12345")

        # Update position
        aircraft.position = "Runway 04L, lined up"
        aircraft.heading = 40

        # Get takeoff clearance
        pilot_msg = "N12345, ready"
        logger.info(f"\nPILOT: {pilot_msg}")

        context.aircraft = aircraft
        atc_response = conversation.get_atc_response(pilot_msg, context)
        logger.info(f"ATC:   {atc_response}")

    if "cleared for takeoff" in atc_response.lower():
        logger.info(f"\nPILOT: Cleared for takeoff runway 04L, N12345")

    # ========================================================================
    # PHASE 4: Departure (brief example)
    # ========================================================================
    logger.info("\n" + "-" * 70)
    logger.info("PHASE 4: DEPARTURE CONTROL (After Takeoff)")
    logger.info("-" * 70)

    aircraft.on_ground = False
    aircraft.altitude = 1500
    aircraft.heading = 45
    aircraft.speed = 90

    context = ATCContext(
        position=ATCPosition.DEPARTURE,
        airport=airport,
        aircraft=aircraft,
        weather=weather
    )

    pilot_msg = "New York Departure, N12345, 1500 climbing 5000"
    logger.info(f"\nPILOT: {pilot_msg}")

    atc_response = conversation.get_atc_response(pilot_msg, context)
    logger.info(f"ATC:   {atc_response}")

    logger.info("\n" + "=" * 70)
    logger.info("DEPARTURE SEQUENCE COMPLETE")
    logger.info("=" * 70)


def simulate_pattern_work():
    """Simulate pattern work at a small airport"""

    logger.info("\n\n" + "=" * 70)
    logger.info("SIMULATING PATTERN WORK: N789SP at KAPA")
    logger.info("=" * 70)

    config = Config()
    client = LLMClient(config)
    conversation = ATCConversation(client)

    # Small airport context
    airport = AirportContext(
        icao="KAPA",
        name="Centennial Airport",
        elevation=5885,
        active_runways=["17L"],
        traffic_pattern="left"
    )

    weather = WeatherContext(
        wind_direction=180,
        wind_speed=8,
        visibility=10.0,
        temperature=20,
        altimeter=30.15,
        weather_conditions="clear"
    )

    aircraft = AircraftContext(
        callsign="N789SP",
        aircraft_type="C172",
        flight_rules="VFR"
    )

    context = ATCContext(
        position=ATCPosition.TOWER,
        airport=airport,
        aircraft=aircraft,
        weather=weather
    )

    # Takeoff
    logger.info("\n--- TAKEOFF ---")
    aircraft.position = "Runway 17L, ready for departure"
    aircraft.on_ground = True

    pilot_msg = "Centennial Tower, N789SP, runway 17L, ready for departure, remaining in the pattern"
    logger.info(f"PILOT: {pilot_msg}")

    atc_response = conversation.get_atc_response(pilot_msg, context)
    logger.info(f"ATC:   {atc_response}")

    # Downwind
    logger.info("\n--- DOWNWIND ---")
    aircraft.on_ground = False
    aircraft.altitude = 6900
    aircraft.position = "Left downwind"

    context.aircraft = aircraft

    pilot_msg = "Centennial Tower, N789SP, left downwind for 17L"
    logger.info(f"PILOT: {pilot_msg}")

    atc_response = conversation.get_atc_response(pilot_msg, context)
    logger.info(f"ATC:   {atc_response}")

    # Landing
    logger.info("\n--- FINAL APPROACH ---")
    aircraft.position = "Final approach runway 17L"
    aircraft.altitude = 6300

    context.aircraft = aircraft

    pilot_msg = "N789SP, turning final runway 17L"
    logger.info(f"PILOT: {pilot_msg}")

    atc_response = conversation.get_atc_response(pilot_msg, context)
    logger.info(f"ATC:   {atc_response}")

    logger.info("\n" + "=" * 70)


def main():
    """Run example scenarios"""

    try:
        # Run departure sequence
        simulate_departure_sequence()

        # Run pattern work
        simulate_pattern_work()

        logger.info("\n\nAll scenarios completed successfully!")
        return True

    except Exception as e:
        logger.error(f"Error during simulation: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
