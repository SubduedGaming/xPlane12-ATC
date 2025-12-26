"""
ATC Controller - Main Controller with State Machine

This module implements the main ATC controller that manages the progression
through different ATC phases (Clearance Delivery -> Ground -> Tower -> Departure)
"""

from enum import Enum
from typing import Optional, Dict, Any, List
from dataclasses import dataclass, field
from datetime import datetime
import logging

from .phraseology import Callsign, RunwayDesignation, AltimeterSetting, PhraseologyValidator

logger = logging.getLogger(__name__)


class ATCPhase(Enum):
    """ATC Communication Phases"""
    CLEARANCE_DELIVERY = "clearance_delivery"
    GROUND = "ground"
    TOWER = "tower"
    DEPARTURE = "departure"
    APPROACH = "approach"  # Future
    COMPLETE = "complete"


class FlightPhase(Enum):
    """Aircraft Flight Phases"""
    COLD_AND_DARK = "cold_and_dark"
    ENGINES_STARTING = "engines_starting"
    READY_FOR_TAXI = "ready_for_taxi"
    TAXIING = "taxiing"
    HOLDING_SHORT = "holding_short"
    LINEUP = "lineup"
    TAKEOFF_ROLL = "takeoff_roll"
    AIRBORNE = "airborne"
    CLIMBING = "climbing"
    CRUISE = "cruise"
    DESCENDING = "descending"
    APPROACH = "approach"
    LANDING = "landing"
    LANDED = "landed"


@dataclass
class FlightPlan:
    """Aircraft flight plan information"""
    callsign: str
    aircraft_type: str
    departure_airport: str
    destination_airport: str
    cruise_altitude: int
    route: str = "vectors"
    squawk: str = "1200"
    departure_procedure: Optional[str] = None
    sid: Optional[str] = None  # Standard Instrument Departure


@dataclass
class ATCContext:
    """Context information for ATC communications"""
    # Airport information
    airport_icao: str
    active_runway: str
    altimeter: float
    altimeter_unit: str = "inHg"
    wind_direction: int = 0
    wind_speed: int = 0

    # Flight information
    flight_plan: Optional[FlightPlan] = None

    # Current state
    current_phase: ATCPhase = ATCPhase.CLEARANCE_DELIVERY
    flight_phase: FlightPhase = FlightPhase.COLD_AND_DARK

    # Clearance information
    cleared_altitude: Optional[int] = None
    assigned_squawk: Optional[str] = None
    departure_frequency: Optional[float] = None

    # Ground information
    taxi_route: List[str] = field(default_factory=list)
    current_position: Optional[str] = None

    # Communication history
    last_transmission: Optional[str] = None
    last_atc_instruction: Optional[str] = None
    awaiting_readback: bool = False

    # Timestamps
    clearance_received_time: Optional[datetime] = None
    taxi_clearance_time: Optional[datetime] = None
    takeoff_time: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert context to dictionary for LLM"""
        return {
            'airport': self.airport_icao,
            'runway': self.active_runway,
            'altimeter': self.altimeter,
            'wind': f"{self.wind_direction:03d} at {self.wind_speed}",
            'atc_phase': self.current_phase.value,
            'flight_phase': self.flight_phase.value,
            'flight_plan': {
                'callsign': self.flight_plan.callsign,
                'aircraft_type': self.flight_plan.aircraft_type,
                'destination': self.flight_plan.destination_airport,
                'altitude': self.flight_plan.cruise_altitude,
                'route': self.flight_plan.route,
            } if self.flight_plan else None,
            'cleared_altitude': self.cleared_altitude,
            'taxi_route': self.taxi_route,
            'awaiting_readback': self.awaiting_readback,
        }


class ATCController:
    """
    Main ATC Controller with state machine

    Manages the progression through different ATC phases and coordinates
    with specialized controllers for each phase.
    """

    def __init__(self, config: Optional[Any] = None, llm_client: Optional[Any] = None):
        """
        Initialize ATC Controller

        Args:
            config: Configuration object
            llm_client: LLM client for generating responses
        """
        self.config = config
        self.llm_client = llm_client
        self.context: Optional[ATCContext] = None
        self.controllers: Dict[ATCPhase, Any] = {}

        logger.info("ATC Controller initialized")

    def initialize_flight(self, flight_plan: FlightPlan, airport_icao: str,
                         runway: str, altimeter: float) -> None:
        """
        Initialize a new flight

        Args:
            flight_plan: Flight plan information
            airport_icao: Departure airport ICAO code
            runway: Active runway designation
            altimeter: Current altimeter setting
        """
        self.context = ATCContext(
            airport_icao=airport_icao,
            active_runway=runway,
            altimeter=altimeter,
            flight_plan=flight_plan,
            current_phase=ATCPhase.CLEARANCE_DELIVERY,
            flight_phase=FlightPhase.READY_FOR_TAXI
        )

        logger.info(f"Flight initialized: {flight_plan.callsign} at {airport_icao}")

    def register_controller(self, phase: ATCPhase, controller: Any) -> None:
        """
        Register a specialized controller for an ATC phase

        Args:
            phase: ATC phase
            controller: Controller instance
        """
        self.controllers[phase] = controller
        logger.debug(f"Registered controller for {phase.value}")

    def process_transmission(self, transmission: str) -> Optional[str]:
        """
        Process a pilot transmission and generate appropriate ATC response

        Args:
            transmission: Pilot's radio transmission

        Returns:
            ATC response or None if no response needed
        """
        if not self.context:
            logger.error("No flight context initialized")
            return None

        # Store the transmission
        self.context.last_transmission = transmission

        # Extract intent from transmission
        intent, data = PhraseologyValidator.extract_intent(transmission)
        logger.info(f"Received transmission: '{transmission}' (intent: {intent})")

        # Get current phase controller
        current_controller = self.controllers.get(self.context.current_phase)

        if not current_controller:
            logger.warning(f"No controller registered for {self.context.current_phase.value}")
            return self._generate_llm_response(transmission)

        # Delegate to phase-specific controller
        try:
            response = current_controller.handle_transmission(
                transmission=transmission,
                intent=intent,
                context=self.context
            )

            if response:
                self.context.last_atc_instruction = response
                logger.info(f"ATC Response: {response}")

            return response

        except Exception as e:
            logger.error(f"Error processing transmission: {e}", exc_info=True)
            return "Standby"

    def update_flight_phase(self, new_phase: FlightPhase) -> None:
        """
        Update the current flight phase

        Args:
            new_phase: New flight phase
        """
        if not self.context:
            return

        old_phase = self.context.flight_phase
        self.context.flight_phase = new_phase

        logger.info(f"Flight phase changed: {old_phase.value} -> {new_phase.value}")

        # Auto-transition ATC phase based on flight phase
        self._check_atc_phase_transition()

    def _check_atc_phase_transition(self) -> None:
        """Check if ATC phase should transition based on flight phase"""
        if not self.context:
            return

        transitions = {
            FlightPhase.TAXIING: ATCPhase.GROUND,
            FlightPhase.HOLDING_SHORT: ATCPhase.TOWER,
            FlightPhase.LINEUP: ATCPhase.TOWER,
            FlightPhase.AIRBORNE: ATCPhase.DEPARTURE,
            FlightPhase.CLIMBING: ATCPhase.DEPARTURE,
        }

        new_atc_phase = transitions.get(self.context.flight_phase)

        if new_atc_phase and new_atc_phase != self.context.current_phase:
            self._transition_atc_phase(new_atc_phase)

    def _transition_atc_phase(self, new_phase: ATCPhase) -> None:
        """
        Transition to a new ATC phase

        Args:
            new_phase: New ATC phase
        """
        if not self.context:
            return

        old_phase = self.context.current_phase
        self.context.current_phase = new_phase

        logger.info(f"ATC phase transition: {old_phase.value} -> {new_phase.value}")

        # Notify controllers of transition
        old_controller = self.controllers.get(old_phase)
        if old_controller and hasattr(old_controller, 'on_exit'):
            old_controller.on_exit(self.context)

        new_controller = self.controllers.get(new_phase)
        if new_controller and hasattr(new_controller, 'on_enter'):
            new_controller.on_enter(self.context)

    def force_transition(self, new_phase: ATCPhase) -> None:
        """
        Manually force transition to a new ATC phase

        Args:
            new_phase: New ATC phase
        """
        self._transition_atc_phase(new_phase)

    def validate_readback(self, readback: str) -> tuple[bool, List[str]]:
        """
        Validate pilot's readback of ATC instruction

        Args:
            readback: Pilot's readback

        Returns:
            Tuple of (is_valid, errors)
        """
        if not self.context or not self.context.last_atc_instruction:
            return True, []

        is_valid, errors = PhraseologyValidator.validate_readback(
            self.context.last_atc_instruction,
            readback
        )

        if is_valid:
            logger.info("Readback correct")
            self.context.awaiting_readback = False
        else:
            logger.warning(f"Readback incorrect: {errors}")

        return is_valid, errors

    def _generate_llm_response(self, transmission: str) -> Optional[str]:
        """
        Generate response using LLM when no specialized controller available

        Args:
            transmission: Pilot transmission

        Returns:
            Generated response
        """
        if not self.llm_client or not self.context:
            return None

        try:
            # Build prompt with context
            prompt = self._build_llm_prompt(transmission)

            # Get response from LLM
            response = self.llm_client.generate(
                prompt=prompt,
                max_tokens=self.config.get('ai.max_tokens', 200) if self.config else 200,
                temperature=self.config.get('ai.temperature', 0.7) if self.config else 0.7
            )

            return response.strip()

        except Exception as e:
            logger.error(f"Error generating LLM response: {e}", exc_info=True)
            return None

    def _build_llm_prompt(self, transmission: str) -> str:
        """
        Build prompt for LLM with current context

        Args:
            transmission: Pilot transmission

        Returns:
            Formatted prompt
        """
        if not self.context:
            return ""

        context_info = self.context.to_dict()

        prompt = f"""You are an air traffic controller at {context_info['airport']}.

Current Situation:
- ATC Phase: {context_info['atc_phase']}
- Flight Phase: {context_info['flight_phase']}
- Active Runway: {context_info['runway']}
- Altimeter: {context_info['altimeter']}
- Wind: {context_info['wind']}

Flight Information:
- Callsign: {context_info['flight_plan']['callsign'] if context_info['flight_plan'] else 'Unknown'}
- Aircraft: {context_info['flight_plan']['aircraft_type'] if context_info['flight_plan'] else 'Unknown'}
- Destination: {context_info['flight_plan']['destination'] if context_info['flight_plan'] else 'Unknown'}

Pilot says: "{transmission}"

Provide a realistic, professional ATC response using standard phraseology. Keep it concise and clear.
Response:"""

        return prompt

    def get_status(self) -> Dict[str, Any]:
        """
        Get current controller status

        Returns:
            Status dictionary
        """
        if not self.context:
            return {'initialized': False}

        return {
            'initialized': True,
            'atc_phase': self.context.current_phase.value,
            'flight_phase': self.context.flight_phase.value,
            'airport': self.context.airport_icao,
            'runway': self.context.active_runway,
            'callsign': self.context.flight_plan.callsign if self.context.flight_plan else None,
            'awaiting_readback': self.context.awaiting_readback,
        }

    def reset(self) -> None:
        """Reset controller state"""
        self.context = None
        logger.info("Controller reset")


class BaseATCController:
    """
    Base class for specialized ATC controllers

    All phase-specific controllers should inherit from this class.
    """

    def __init__(self, config: Optional[Any] = None, llm_client: Optional[Any] = None):
        """
        Initialize base controller

        Args:
            config: Configuration object
            llm_client: LLM client for generating responses
        """
        self.config = config
        self.llm_client = llm_client
        self.logger = logging.getLogger(self.__class__.__name__)

    def handle_transmission(self, transmission: str, intent: Optional[str],
                          context: ATCContext) -> Optional[str]:
        """
        Handle pilot transmission

        Args:
            transmission: Pilot's transmission
            intent: Extracted intent
            context: Current ATC context

        Returns:
            ATC response or None
        """
        raise NotImplementedError("Subclasses must implement handle_transmission")

    def on_enter(self, context: ATCContext) -> None:
        """
        Called when this controller becomes active

        Args:
            context: Current ATC context
        """
        self.logger.info(f"Entering {self.__class__.__name__}")

    def on_exit(self, context: ATCContext) -> None:
        """
        Called when this controller becomes inactive

        Args:
            context: Current ATC context
        """
        self.logger.info(f"Exiting {self.__class__.__name__}")

    def _format_response(self, template: str, **kwargs) -> str:
        """
        Format response template with parameters

        Args:
            template: Response template
            **kwargs: Template parameters

        Returns:
            Formatted response
        """
        try:
            return template.format(**kwargs)
        except KeyError as e:
            self.logger.error(f"Missing template parameter: {e}")
            return template

    def _use_llm_fallback(self, transmission: str, context: ATCContext,
                         system_prompt: str) -> Optional[str]:
        """
        Use LLM as fallback for handling transmission

        Args:
            transmission: Pilot transmission
            context: ATC context
            system_prompt: System prompt for LLM

        Returns:
            Generated response
        """
        if not self.llm_client:
            return None

        try:
            prompt = f"""{system_prompt}

Current Context: {context.to_dict()}

Pilot says: "{transmission}"

Provide a realistic ATC response:"""

            response = self.llm_client.generate(
                prompt=prompt,
                max_tokens=self.config.get('ai.max_tokens', 200) if self.config else 200,
                temperature=self.config.get('ai.temperature', 0.7) if self.config else 0.7
            )

            return response.strip()

        except Exception as e:
            self.logger.error(f"Error in LLM fallback: {e}", exc_info=True)
            return None
