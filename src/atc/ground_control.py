"""
Ground Control Controller

Handles ground movement and taxi instructions.
"""

from typing import Optional, List
from datetime import datetime

from .controller import BaseATCController, ATCContext, ATCPhase, FlightPhase
from .phraseology import (
    Callsign, RunwayDesignation, ATCPhrase, get_time_of_day
)


class GroundControlController(BaseATCController):
    """
    Ground Control Controller

    Responsibilities:
    - Issue taxi clearances
    - Manage ground traffic
    - Provide hold short instructions
    - Coordinate runway crossings
    - Hand off to Tower
    """

    def __init__(self, config=None, llm_client=None):
        """
        Initialize Ground Control controller

        Args:
            config: Configuration object
            llm_client: LLM client for generating responses
        """
        super().__init__(config, llm_client)
        self.taxi_clearance_given = False
        self.at_holding_point = False
        self.runway_crossing_approved = False

    def handle_transmission(self, transmission: str, intent: Optional[str],
                          context: ATCContext) -> Optional[str]:
        """
        Handle pilot transmission for ground control

        Args:
            transmission: Pilot's transmission
            intent: Extracted intent
            context: Current ATC context

        Returns:
            ATC response
        """
        transmission_lower = transmission.lower()

        # Handle taxi request
        if intent == 'request_taxi' or 'taxi' in transmission_lower:
            if not self.taxi_clearance_given:
                return self._provide_taxi_clearance(context)
            else:
                return self._acknowledge_taxi_request(context)

        # Handle holding short report
        elif intent == 'holding_short' or 'holding short' in transmission_lower:
            return self._acknowledge_holding_short(context)

        # Handle position reports
        elif 'position' in transmission_lower or 'at' in transmission_lower:
            return self._acknowledge_position(transmission, context)

        # Handle ready for departure (transition to tower)
        elif intent == 'ready_takeoff' or 'ready' in transmission_lower:
            return self._handoff_to_tower(context)

        # Handle taxi clearance readback
        elif self._is_taxi_readback(transmission_lower):
            return self._verify_taxi_readback(transmission, context)

        # Handle requests for progressive taxi
        elif 'progressive' in transmission_lower:
            return self._provide_progressive_taxi(context)

        # Fallback to LLM
        else:
            return self._use_llm_fallback(
                transmission,
                context,
                "You are a Ground Control controller managing aircraft taxi and ground movements."
            )

    def _provide_taxi_clearance(self, context: ATCContext) -> str:
        """
        Provide taxi clearance to aircraft

        Args:
            context: ATC context

        Returns:
            Taxi clearance
        """
        if not context.flight_plan:
            return "Standby"

        callsign = Callsign(context.flight_plan.callsign)
        runway = RunwayDesignation(context.active_runway)

        # Determine taxi route (in production, this would use airport diagram)
        taxi_route = self._generate_taxi_route(context)
        context.taxi_route = taxi_route

        # Build taxi clearance
        if len(taxi_route) > 0:
            taxiway_list = ', '.join(taxi_route)
            clearance = (
                f"{callsign.short_form}, "
                f"taxi to runway {runway.spoken} via {taxiway_list}, "
                f"hold short runway {runway.spoken}"
            )
        else:
            # Simple clearance
            clearance = (
                f"{callsign.short_form}, "
                f"taxi to runway {runway.spoken}, "
                f"hold short"
            )

        self.taxi_clearance_given = True
        context.taxi_clearance_time = datetime.now()
        context.awaiting_readback = True
        context.flight_phase = FlightPhase.TAXIING

        self.logger.info(f"Taxi clearance issued to {callsign.raw}: {taxiway_list if taxi_route else 'direct'}")

        return clearance

    def _verify_taxi_readback(self, readback: str, context: ATCContext) -> str:
        """
        Verify pilot's readback of taxi clearance

        Args:
            readback: Pilot's readback
            context: ATC context

        Returns:
            Verification response
        """
        if not self.taxi_clearance_given:
            return "Negative"

        readback_lower = readback.lower()

        # Check for runway in readback
        runway = RunwayDesignation(context.active_runway)
        runway_numbers = runway.number

        errors = []

        if runway_numbers not in readback:
            errors.append("runway")

        # Check for hold short
        if 'hold short' not in readback_lower and 'holding short' not in readback_lower:
            errors.append("hold short instruction")

        if errors:
            callsign = Callsign(context.flight_plan.callsign) if context.flight_plan else None
            error_msg = "Negative, "
            if len(errors) == 1:
                error_msg += f"verify {errors[0]}"
            else:
                error_msg += f"verify {' and '.join(errors)}"

            if callsign:
                error_msg = f"{callsign.short_form}, {error_msg}"

            return error_msg
        else:
            callsign = Callsign(context.flight_plan.callsign) if context.flight_plan else None
            context.awaiting_readback = False

            response = "Readback correct"
            if callsign:
                response = f"{callsign.short_form}, {response}"

            return response

    def _acknowledge_holding_short(self, context: ATCContext) -> str:
        """
        Acknowledge aircraft holding short of runway

        Args:
            context: ATC context

        Returns:
            Acknowledgement
        """
        callsign = Callsign(context.flight_plan.callsign) if context.flight_plan else None

        self.at_holding_point = True
        context.flight_phase = FlightPhase.HOLDING_SHORT

        # Ready to hand off to tower
        response = "Roger"
        if callsign:
            response = f"{callsign.short_form}, {response}"

        self.logger.info(f"{callsign.raw if callsign else 'Aircraft'} holding short")

        return response

    def _acknowledge_position(self, transmission: str, context: ATCContext) -> str:
        """
        Acknowledge position report

        Args:
            transmission: Pilot transmission
            context: ATC context

        Returns:
            Acknowledgement
        """
        callsign = Callsign(context.flight_plan.callsign) if context.flight_plan else None

        # Extract position from transmission
        position = self._extract_position(transmission)
        if position:
            context.current_position = position

        response = "Roger"
        if callsign:
            response = f"{callsign.short_form}, {response}"

        return response

    def _acknowledge_taxi_request(self, context: ATCContext) -> str:
        """
        Acknowledge additional taxi request (already taxiing)

        Args:
            context: ATC context

        Returns:
            Acknowledgement or additional instruction
        """
        callsign = Callsign(context.flight_plan.callsign) if context.flight_plan else None

        response = "Continue taxi"
        if callsign:
            response = f"{callsign.short_form}, {response}"

        return response

    def _provide_progressive_taxi(self, context: ATCContext) -> str:
        """
        Provide progressive taxi instructions (step-by-step)

        Args:
            context: ATC context

        Returns:
            Progressive taxi instruction
        """
        callsign = Callsign(context.flight_plan.callsign) if context.flight_plan else None

        # In production, this would provide detailed step-by-step instructions
        # For MVP, acknowledge and provide next segment

        if context.taxi_route and len(context.taxi_route) > 0:
            next_taxiway = context.taxi_route[0]
            response = f"Roger, taxi via {next_taxiway}, advise reaching {next_taxiway}"
        else:
            response = "Roger, continue straight ahead"

        if callsign:
            response = f"{callsign.short_form}, {response}"

        return response

    def _handoff_to_tower(self, context: ATCContext) -> str:
        """
        Hand off aircraft to tower control

        Args:
            context: ATC context

        Returns:
            Handoff instruction
        """
        callsign = Callsign(context.flight_plan.callsign) if context.flight_plan else None

        # Ensure aircraft is at holding point
        if not self.at_holding_point:
            response = "Hold short, contact Tower when holding"
            if callsign:
                response = f"{callsign.short_form}, {response}"
            return response

        # Get tower frequency
        tower_freq = self._get_tower_frequency(context.airport_icao)

        if tower_freq:
            from .phraseology import format_frequency
            freq_spoken = format_frequency(tower_freq)
            response = f"Contact Tower on {freq_spoken}"
        else:
            response = "Contact Tower"

        if callsign:
            response = f"{callsign.short_form}, {response}"

        self.logger.info(f"Handoff to Tower: {callsign.raw if callsign else 'Unknown'}")

        return response

    def _generate_taxi_route(self, context: ATCContext) -> List[str]:
        """
        Generate taxi route for aircraft

        Args:
            context: ATC context

        Returns:
            List of taxiway names
        """
        # In production, this would use airport diagram and current traffic
        # For MVP, generate simple route based on airport

        airport_routes = {
            'EGLL': ['A', 'B'],
            'KJFK': ['A', 'B', 'D'],
            'KLAX': ['D', 'E'],
            'LFPG': ['K', 'S'],
        }

        return airport_routes.get(context.airport_icao, ['A'])

    def _extract_position(self, transmission: str) -> Optional[str]:
        """
        Extract position from pilot transmission

        Args:
            transmission: Pilot transmission

        Returns:
            Extracted position or None
        """
        # Simple extraction - look for taxiway letters/numbers
        import re

        # Look for patterns like "at A", "on taxiway A", "A5", etc.
        pattern = r'(?:at|on)\s+(?:taxiway\s+)?([A-Z]\d?)'
        match = re.search(pattern, transmission, re.IGNORECASE)

        if match:
            return match.group(1).upper()

        return None

    def _is_taxi_readback(self, transmission: str) -> bool:
        """
        Check if transmission is a taxi clearance readback

        Args:
            transmission: Pilot transmission

        Returns:
            True if taxi readback detected
        """
        indicators = [
            'taxi',
            'hold short',
            'runway',
            'via',
        ]

        # Must contain multiple indicators to be a readback
        count = sum(1 for indicator in indicators if indicator in transmission)
        return count >= 2

    def _get_tower_frequency(self, airport_icao: str) -> Optional[float]:
        """
        Get tower frequency for airport

        Args:
            airport_icao: Airport ICAO code

        Returns:
            Tower frequency in MHz or None
        """
        # In production, this would come from airport database
        tower_frequencies = {
            'EGLL': 118.700,
            'KJFK': 119.100,
            'KLAX': 120.950,
            'LFPG': 118.150,
        }

        return tower_frequencies.get(airport_icao)

    def on_enter(self, context: ATCContext) -> None:
        """Called when entering ground control phase"""
        super().on_enter(context)
        self.taxi_clearance_given = False
        self.at_holding_point = False

    def on_exit(self, context: ATCContext) -> None:
        """Called when exiting ground control phase"""
        super().on_exit(context)

        if not self.at_holding_point:
            self.logger.warning("Exiting ground control before reaching holding point")
