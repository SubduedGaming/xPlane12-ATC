"""
Tower Controller

Handles runway operations, takeoff and landing clearances.
"""

from typing import Optional
from datetime import datetime

from .controller import BaseATCController, ATCContext, ATCPhase, FlightPhase
from .phraseology import (
    Callsign, RunwayDesignation, ATCPhrase, format_altitude
)


class TowerController(BaseATCController):
    """
    Tower Controller

    Responsibilities:
    - Issue line up and wait instructions
    - Issue takeoff clearances
    - Issue landing clearances
    - Manage runway operations
    - Coordinate with departure/approach
    - Handle go-arounds
    """

    def __init__(self, config=None, llm_client=None):
        """
        Initialize Tower controller

        Args:
            config: Configuration object
            llm_client: LLM client for generating responses
        """
        super().__init__(config, llm_client)
        self.lineup_cleared = False
        self.takeoff_cleared = False
        self.runway_occupied = False
        self.traffic_conflict = False

    def handle_transmission(self, transmission: str, intent: Optional[str],
                          context: ATCContext) -> Optional[str]:
        """
        Handle pilot transmission for tower control

        Args:
            transmission: Pilot's transmission
            intent: Extracted intent
            context: Current ATC context

        Returns:
            ATC response
        """
        transmission_lower = transmission.lower()

        # Handle ready for departure
        if intent == 'ready_takeoff' or 'ready' in transmission_lower:
            if not self.lineup_cleared:
                return self._issue_lineup_clearance(context)
            elif self.lineup_cleared and not self.takeoff_cleared:
                return self._issue_takeoff_clearance(context)
            else:
                return self._acknowledge_ready(context)

        # Handle lineup position
        elif 'in position' in transmission_lower or 'holding' in transmission_lower:
            if not self.takeoff_cleared:
                return self._issue_takeoff_clearance(context)
            else:
                return self._acknowledge_position(context)

        # Handle airborne report
        elif 'airborne' in transmission_lower or 'off' in transmission_lower:
            return self._acknowledge_airborne(context)

        # Handle lineup clearance readback
        elif self._is_lineup_readback(transmission_lower):
            return self._verify_lineup_readback(transmission, context)

        # Handle takeoff clearance readback
        elif self._is_takeoff_readback(transmission_lower):
            return self._verify_takeoff_readback(transmission, context)

        # Handle abort/reject takeoff
        elif 'abort' in transmission_lower or 'reject' in transmission_lower:
            return self._handle_abort_takeoff(context)

        # Fallback to LLM
        else:
            return self._use_llm_fallback(
                transmission,
                context,
                "You are a Tower controller managing runway operations and takeoff clearances."
            )

    def _issue_lineup_clearance(self, context: ATCContext) -> str:
        """
        Issue line up and wait clearance

        Args:
            context: ATC context

        Returns:
            Lineup clearance
        """
        if not context.flight_plan:
            return "Standby"

        # Check if runway is available
        if self.runway_occupied:
            callsign = Callsign(context.flight_plan.callsign)
            return f"{callsign.short_form}, hold position, traffic on runway"

        callsign = Callsign(context.flight_plan.callsign)
        runway = RunwayDesignation(context.active_runway)

        # Issue lineup clearance
        clearance = f"{callsign.short_form}, runway {runway.spoken}, line up and wait"

        # Add traffic information if needed
        if self.traffic_conflict:
            clearance += ", traffic on final"

        self.lineup_cleared = True
        context.flight_phase = FlightPhase.LINEUP
        context.awaiting_readback = True

        self.logger.info(f"Lineup clearance issued to {callsign.raw}")

        return clearance

    def _issue_takeoff_clearance(self, context: ATCContext) -> str:
        """
        Issue takeoff clearance

        Args:
            context: ATC context

        Returns:
            Takeoff clearance
        """
        if not context.flight_plan:
            return "Standby"

        # Safety check - must be lined up
        if not self.lineup_cleared:
            callsign = Callsign(context.flight_plan.callsign)
            return f"{callsign.short_form}, negative, line up and wait runway {context.active_runway}"

        # Check for traffic conflicts
        if self.traffic_conflict:
            callsign = Callsign(context.flight_plan.callsign)
            return f"{callsign.short_form}, hold position, traffic on final"

        callsign = Callsign(context.flight_plan.callsign)
        runway = RunwayDesignation(context.active_runway)

        # Build takeoff clearance with wind
        wind_info = self._format_wind(context.wind_direction, context.wind_speed)

        clearance = f"{callsign.short_form}, runway {runway.spoken}, cleared for takeoff"

        if wind_info:
            clearance += f", wind {wind_info}"

        self.takeoff_cleared = True
        self.runway_occupied = True
        context.flight_phase = FlightPhase.TAKEOFF_ROLL
        context.awaiting_readback = True
        context.takeoff_time = datetime.now()

        self.logger.info(f"Takeoff clearance issued to {callsign.raw}")

        return clearance

    def _acknowledge_airborne(self, context: ATCContext) -> str:
        """
        Acknowledge aircraft airborne and hand off to departure

        Args:
            context: ATC context

        Returns:
            Handoff to departure
        """
        if not context.flight_plan:
            return "Roger"

        callsign = Callsign(context.flight_plan.callsign)

        # Clear runway
        self.runway_occupied = False
        context.flight_phase = FlightPhase.AIRBORNE

        # Hand off to departure control
        departure_freq = self._get_departure_frequency(context.airport_icao)

        if departure_freq:
            from .phraseology import format_frequency
            freq_spoken = format_frequency(departure_freq)
            response = f"{callsign.short_form}, contact Departure on {freq_spoken}"
        else:
            response = f"{callsign.short_form}, contact Departure"

        self.logger.info(f"Aircraft airborne, handoff to Departure: {callsign.raw}")

        return response

    def _acknowledge_ready(self, context: ATCContext) -> str:
        """
        Acknowledge aircraft ready (already cleared)

        Args:
            context: ATC context

        Returns:
            Acknowledgement
        """
        callsign = Callsign(context.flight_plan.callsign) if context.flight_plan else None

        response = "Roger"
        if callsign:
            response = f"{callsign.short_form}, {response}"

        return response

    def _acknowledge_position(self, context: ATCContext) -> str:
        """
        Acknowledge position report

        Args:
            context: ATC context

        Returns:
            Acknowledgement
        """
        callsign = Callsign(context.flight_plan.callsign) if context.flight_plan else None

        response = "Roger"
        if callsign:
            response = f"{callsign.short_form}, {response}"

        return response

    def _verify_lineup_readback(self, readback: str, context: ATCContext) -> str:
        """
        Verify lineup clearance readback

        Args:
            readback: Pilot's readback
            context: ATC context

        Returns:
            Verification response
        """
        readback_lower = readback.lower()

        errors = []

        # Check for runway
        runway = RunwayDesignation(context.active_runway)
        if runway.number not in readback:
            errors.append("runway")

        # Check for "line up and wait"
        if 'line up' not in readback_lower and 'lineup' not in readback_lower:
            errors.append("line up and wait")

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

    def _verify_takeoff_readback(self, readback: str, context: ATCContext) -> str:
        """
        Verify takeoff clearance readback

        Args:
            readback: Pilot's readback
            context: ATC context

        Returns:
            Verification response
        """
        readback_lower = readback.lower()

        errors = []

        # Check for runway
        runway = RunwayDesignation(context.active_runway)
        if runway.number not in readback:
            errors.append("runway")

        # Check for "cleared for takeoff"
        if 'cleared for takeoff' not in readback_lower and 'cleared takeoff' not in readback_lower:
            errors.append("clearance")

        if errors:
            callsign = Callsign(context.flight_plan.callsign) if context.flight_plan else None

            # Critical error - takeoff clearance must be read back correctly
            error_msg = "NEGATIVE, "
            if len(errors) == 1:
                error_msg += f"verify {errors[0]}"
            else:
                error_msg += f"verify {' and '.join(errors)}"

            error_msg += ", hold position"

            if callsign:
                error_msg = f"{callsign.short_form}, {error_msg}"

            # Revoke takeoff clearance
            self.takeoff_cleared = False
            context.flight_phase = FlightPhase.LINEUP

            return error_msg
        else:
            callsign = Callsign(context.flight_plan.callsign) if context.flight_plan else None
            context.awaiting_readback = False

            # For takeoff clearance, just acknowledge correct readback
            response = "Affirmative"
            if callsign:
                response = f"{callsign.short_form}, {response}"

            return response

    def _handle_abort_takeoff(self, context: ATCContext) -> str:
        """
        Handle aborted/rejected takeoff

        Args:
            context: ATC context

        Returns:
            ATC response
        """
        callsign = Callsign(context.flight_plan.callsign) if context.flight_plan else None

        # Acknowledge abort
        response = "Roger, abort, exit runway when able"

        if callsign:
            response = f"{callsign.short_form}, {response}"

        # Reset clearances
        self.lineup_cleared = False
        self.takeoff_cleared = False
        self.runway_occupied = True
        context.flight_phase = FlightPhase.HOLDING_SHORT

        self.logger.warning(f"Takeoff aborted: {callsign.raw if callsign else 'Unknown'}")

        return response

    def _format_wind(self, direction: int, speed: int) -> Optional[str]:
        """
        Format wind information for transmission

        Args:
            direction: Wind direction in degrees
            speed: Wind speed in knots

        Returns:
            Formatted wind string or None if calm
        """
        if speed < 3:
            return "calm"

        from .phraseology import PhoneticAlphabet

        # Format direction as 3 digits
        dir_str = f"{direction:03d}"
        dir_spoken = ' '.join([PhoneticAlphabet.NUMBERS.get(d, d) for d in dir_str])

        # Format speed
        speed_spoken = str(speed)

        return f"{dir_spoken} at {speed_spoken}"

    def _is_lineup_readback(self, transmission: str) -> bool:
        """
        Check if transmission is lineup clearance readback

        Args:
            transmission: Pilot transmission

        Returns:
            True if lineup readback detected
        """
        return ('line up' in transmission or 'lineup' in transmission) and \
               ('runway' in transmission or any(c.isdigit() for c in transmission))

    def _is_takeoff_readback(self, transmission: str) -> bool:
        """
        Check if transmission is takeoff clearance readback

        Args:
            transmission: Pilot transmission

        Returns:
            True if takeoff readback detected
        """
        return 'cleared for takeoff' in transmission or \
               ('cleared takeoff' in transmission and 'runway' in transmission)

    def _get_departure_frequency(self, airport_icao: str) -> Optional[float]:
        """
        Get departure control frequency for airport

        Args:
            airport_icao: Airport ICAO code

        Returns:
            Departure frequency in MHz or None
        """
        # In production, this would come from airport database
        departure_frequencies = {
            'EGLL': 119.725,
            'KJFK': 125.050,
            'KLAX': 124.900,
            'LFPG': 119.250,
        }

        return departure_frequencies.get(airport_icao)

    def set_traffic_conflict(self, has_conflict: bool) -> None:
        """
        Set traffic conflict flag

        Args:
            has_conflict: Whether there is a traffic conflict
        """
        self.traffic_conflict = has_conflict
        self.logger.info(f"Traffic conflict: {has_conflict}")

    def set_runway_occupied(self, is_occupied: bool) -> None:
        """
        Set runway occupied status

        Args:
            is_occupied: Whether runway is occupied
        """
        self.runway_occupied = is_occupied
        self.logger.info(f"Runway occupied: {is_occupied}")

    def on_enter(self, context: ATCContext) -> None:
        """Called when entering tower control phase"""
        super().on_enter(context)
        self.lineup_cleared = False
        self.takeoff_cleared = False

        # Runway may be occupied by other traffic
        # In production, this would be checked against traffic state

    def on_exit(self, context: ATCContext) -> None:
        """Called when exiting tower control phase"""
        super().on_exit(context)

        if not self.takeoff_cleared:
            self.logger.warning("Exiting tower control without takeoff clearance")
