"""
ATC Package - Air Traffic Control Logic System

This package provides a comprehensive ATC controller system with:
- Standard phraseology validation and formatting
- State machine for ATC phase progression
- Specialized controllers for each ATC phase
- Integration with LLM for flexible responses
"""

from .phraseology import (
    PhoneticAlphabet,
    Callsign,
    CallsignType,
    RunwayDesignation,
    AltimeterSetting,
    ATCPhrase,
    PhraseologyValidator,
    format_altitude,
    format_heading,
    format_frequency,
    get_time_of_day,
)

from .controller import (
    ATCPhase,
    FlightPhase,
    FlightPlan,
    ATCContext,
    ATCController,
    BaseATCController,
)

from .clearance_delivery import ClearanceDeliveryController
from .ground_control import GroundControlController
from .tower import TowerController


__all__ = [
    # Phraseology
    'PhoneticAlphabet',
    'Callsign',
    'CallsignType',
    'RunwayDesignation',
    'AltimeterSetting',
    'ATCPhrase',
    'PhraseologyValidator',
    'format_altitude',
    'format_heading',
    'format_frequency',
    'get_time_of_day',

    # Controller
    'ATCPhase',
    'FlightPhase',
    'FlightPlan',
    'ATCContext',
    'ATCController',
    'BaseATCController',

    # Specialized Controllers
    'ClearanceDeliveryController',
    'GroundControlController',
    'TowerController',
]


def create_atc_system(config=None, llm_client=None):
    """
    Factory function to create a complete ATC system with all controllers

    Args:
        config: Configuration object
        llm_client: LLM client for generating responses

    Returns:
        Configured ATCController instance with all phase controllers registered

    Example:
        >>> from src.atc import create_atc_system
        >>> from src.config import Config
        >>>
        >>> config = Config()
        >>> atc = create_atc_system(config=config)
        >>>
        >>> # Initialize flight
        >>> flight_plan = FlightPlan(
        ...     callsign="AAL123",
        ...     aircraft_type="B738",
        ...     departure_airport="KJFK",
        ...     destination_airport="KLAX",
        ...     cruise_altitude=35000
        ... )
        >>> atc.initialize_flight(flight_plan, "KJFK", "31L", 29.92)
        >>>
        >>> # Process pilot transmissions
        >>> response = atc.process_transmission("AAL123 request IFR clearance")
        >>> print(response)
    """
    # Create main controller
    controller = ATCController(config=config, llm_client=llm_client)

    # Create and register specialized controllers
    clearance_delivery = ClearanceDeliveryController(config=config, llm_client=llm_client)
    ground_control = GroundControlController(config=config, llm_client=llm_client)
    tower_control = TowerController(config=config, llm_client=llm_client)

    # Register controllers for each phase
    controller.register_controller(ATCPhase.CLEARANCE_DELIVERY, clearance_delivery)
    controller.register_controller(ATCPhase.GROUND, ground_control)
    controller.register_controller(ATCPhase.TOWER, tower_control)

    return controller


# Version information
__version__ = '0.1.0'
__author__ = 'XPlane ATC AI Team'
