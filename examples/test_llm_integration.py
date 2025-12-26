#!/usr/bin/env python3
"""
Test script for LLM integration system

This script demonstrates how to use the LLM client and prompt system
for ATC communications.

Usage:
    python examples/test_llm_integration.py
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
    create_atc_prompt
)

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_basic_client():
    """Test basic LLM client functionality"""
    logger.info("=" * 60)
    logger.info("Testing Basic LLM Client")
    logger.info("=" * 60)

    try:
        # Load configuration
        config = Config()
        logger.info(f"Configuration loaded: {config}")

        # Create client
        client = LLMClient(config)
        logger.info(f"LLM Client initialized: {client}")

        # Simple test
        messages = [
            LLMMessage(
                role="system",
                content="You are a helpful assistant. Respond in one sentence."
            ),
            LLMMessage(
                role="user",
                content="What is ATC in aviation?"
            )
        ]

        logger.info("Generating response...")
        response = client.generate(messages, temperature=0.7, max_tokens=100)

        logger.info(f"\nResponse received:")
        logger.info(f"  Provider: {response.provider}")
        logger.info(f"  Model: {response.model}")
        logger.info(f"  Content: {response.content}")
        logger.info(f"  Tokens: {response.total_tokens}")
        logger.info(f"  Latency: {response.latency_ms:.2f}ms")

        return True

    except Exception as e:
        logger.error(f"Basic client test failed: {e}")
        return False


def test_atc_ground_control():
    """Test ATC ground control scenario"""
    logger.info("\n" + "=" * 60)
    logger.info("Testing ATC Ground Control Scenario")
    logger.info("=" * 60)

    try:
        # Load configuration
        config = Config()
        client = LLMClient(config)

        # Create context for KJFK ground control
        airport = AirportContext(
            icao="KJFK",
            name="John F Kennedy International Airport",
            elevation=13,
            active_runways=["04L", "04R"],
            departure_runway="04L",
            traffic_pattern="left"
        )

        aircraft = AircraftContext(
            callsign="AAL123",
            aircraft_type="B738",
            position="Gate 5",
            on_ground=True,
            flight_rules="IFR",
            destination="KLAX"
        )

        weather = WeatherContext(
            wind_direction=40,
            wind_speed=12,
            visibility=10.0,
            altimeter=29.92,
            temperature=18,
            weather_conditions="clear skies"
        )

        context = ATCContext(
            position=ATCPosition.GROUND,
            airport=airport,
            aircraft=aircraft,
            weather=weather,
            atis_code="Information Bravo"
        )

        # Build prompts
        builder = ATCPromptBuilder()
        system_prompt = builder.build_system_prompt(context)
        user_prompt = builder.build_user_prompt(
            "JFK Ground, AAL123, ready to taxi, Information Bravo",
            context
        )

        logger.info(f"\nSystem Prompt Preview:")
        logger.info(f"{system_prompt[:300]}...")

        logger.info(f"\nUser Prompt:")
        logger.info(f"{user_prompt}")

        # Generate response
        messages = [
            LLMMessage(role="system", content=system_prompt),
            LLMMessage(role="user", content=user_prompt)
        ]

        logger.info("\nGenerating ATC response...")
        response = client.generate(messages, temperature=0.7, max_tokens=200)

        logger.info(f"\nATC Response:")
        logger.info(f"  {response.content}")
        logger.info(f"\nMetadata:")
        logger.info(f"  Provider: {response.provider}")
        logger.info(f"  Model: {response.model}")
        logger.info(f"  Latency: {response.latency_ms:.2f}ms")

        # Format response
        formatter = ATCResponseFormatter()
        formatted = formatter.format_response(
            response.content,
            aircraft.callsign,
            ATCPosition.GROUND
        )
        logger.info(f"\nFormatted Response:")
        logger.info(f"  {formatted}")

        return True

    except Exception as e:
        logger.error(f"Ground control test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_atc_clearance_delivery():
    """Test ATC clearance delivery scenario"""
    logger.info("\n" + "=" * 60)
    logger.info("Testing ATC Clearance Delivery Scenario")
    logger.info("=" * 60)

    try:
        config = Config()
        client = LLMClient(config)

        # Use convenience function
        system_prompt, user_prompt = create_atc_prompt(
            position=ATCPosition.CLEARANCE_DELIVERY,
            pilot_message="Clearance, N12345, IFR to KORD, request clearance",
            callsign="N12345",
            airport_icao="KMDW",
            airport_name="Chicago Midway International Airport",
            aircraft_type="C172",
            flight_rules="IFR",
            destination="KORD",
            position="Ramp",
            on_ground=True,
            wind_direction=180,
            wind_speed=8,
            altimeter=30.12
        )

        logger.info(f"\nGenerating clearance delivery response...")

        messages = [
            LLMMessage(role="system", content=system_prompt),
            LLMMessage(role="user", content=user_prompt)
        ]

        response = client.generate(messages, temperature=0.7, max_tokens=250)

        logger.info(f"\nATC Clearance:")
        logger.info(f"  {response.content}")

        # Extract clearance items
        formatter = ATCResponseFormatter()
        items = formatter.extract_clearance_items(response.content)

        logger.info(f"\nExtracted Clearance Items:")
        for key, value in items.items():
            if value:
                logger.info(f"  {key.replace('_', ' ').title()}: {value}")

        return True

    except Exception as e:
        logger.error(f"Clearance delivery test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_atc_tower():
    """Test ATC tower scenario"""
    logger.info("\n" + "=" * 60)
    logger.info("Testing ATC Tower Scenario")
    logger.info("=" * 60)

    try:
        config = Config()
        client = LLMClient(config)

        airport = AirportContext(
            icao="KLAX",
            name="Los Angeles International Airport",
            elevation=126,
            active_runways=["24L", "24R"],
            departure_runway="24L"
        )

        aircraft = AircraftContext(
            callsign="UAL456",
            aircraft_type="B77W",
            position="Runway 24L, ready for departure",
            on_ground=True,
            heading=240,
            flight_rules="IFR",
            destination="EGLL"
        )

        weather = WeatherContext(
            wind_direction=250,
            wind_speed=15,
            visibility=10.0,
            altimeter=29.87,
            temperature=22,
            weather_conditions="scattered clouds"
        )

        context = ATCContext(
            position=ATCPosition.TOWER,
            airport=airport,
            aircraft=aircraft,
            weather=weather
        )

        builder = ATCPromptBuilder()
        system_prompt = builder.build_system_prompt(context)
        user_prompt = builder.build_user_prompt(
            "Tower, UAL456, ready for departure",
            context
        )

        messages = [
            LLMMessage(role="system", content=system_prompt),
            LLMMessage(role="user", content=user_prompt)
        ]

        logger.info("\nGenerating tower response...")
        response = client.generate(messages, temperature=0.7, max_tokens=150)

        logger.info(f"\nTower Response:")
        logger.info(f"  {response.content}")

        return True

    except Exception as e:
        logger.error(f"Tower test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_simple_api():
    """Test simple API"""
    logger.info("\n" + "=" * 60)
    logger.info("Testing Simple API")
    logger.info("=" * 60)

    try:
        config = Config()
        client = LLMClient(config)

        # Use simple generation
        response_text = client.generate_simple(
            prompt="Request taxi to runway 27",
            system_prompt="You are ground control at KSEA. Respond with a short taxi clearance.",
            temperature=0.7,
            max_tokens=100
        )

        logger.info(f"\nSimple Response:")
        logger.info(f"  {response_text}")

        return True

    except Exception as e:
        logger.error(f"Simple API test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests"""
    logger.info("Starting LLM Integration Tests\n")

    tests = [
        ("Basic Client", test_basic_client),
        ("Simple API", test_simple_api),
        ("Ground Control", test_atc_ground_control),
        ("Clearance Delivery", test_atc_clearance_delivery),
        ("Tower", test_atc_tower),
    ]

    results = {}

    for test_name, test_func in tests:
        try:
            results[test_name] = test_func()
        except Exception as e:
            logger.error(f"Test '{test_name}' crashed: {e}")
            results[test_name] = False

    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("Test Summary")
    logger.info("=" * 60)

    for test_name, passed in results.items():
        status = "PASSED" if passed else "FAILED"
        logger.info(f"  {test_name}: {status}")

    total = len(results)
    passed = sum(1 for p in results.values() if p)
    logger.info(f"\nTotal: {passed}/{total} tests passed")

    return passed == total


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
