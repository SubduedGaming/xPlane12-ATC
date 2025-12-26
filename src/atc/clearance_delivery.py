"""
Clearance Delivery Controller

Handles IFR clearance delivery communications before taxi.
"""

from typing import Optional
from datetime import datetime

from .controller import BaseATCController, ATCContext, ATCPhase, FlightPhase
from .phraseology import (
    Callsign, RunwayDesignation, AltimeterSetting,
    ATCPhrase, get_time_of_day, format_altitude
)


class ClearanceDeliveryController(BaseATCController):
    """
    Clearance Delivery Controller

    Responsibilities:
    - Provide IFR clearance
    - Assign squawk codes
    - Confirm departure procedures
    - Provide initial altimeter setting
    """

    def __init__(self, config=None, llm_client=None):
        """
        Initialize Clearance Delivery controller

        Args:
            config: Configuration object
            llm_client: LLM client for generating responses
        """
        super().__init__(config, llm_client)
        self.clearance_given = False
        self.readback_verified = False

    def handle_transmission(self, transmission: str, intent: Optional[str],
                          context: ATCContext) -> Optional[str]:
        """
        Handle pilot transmission for clearance delivery

        Args:
            transmission: Pilot's transmission
            intent: Extracted intent
            context: Current ATC context

        Returns:
            ATC response
        """
        transmission_lower = transmission.lower()

        # Handle clearance request
        if intent == 'request_clearance' or 'clearance' in transmission_lower:
            return self._provide_clearance(context)

        # Handle readback
        elif intent == 'readback' or self._is_readback(transmission_lower):
            return self._verify_readback(transmission, context)

        # Handle acknowledgements
        elif intent in ['wilco', 'roger']:
            if self.clearance_given and self.readback_verified:
                return self._handoff_to_ground(context)
            return None

        # Handle requests for information
        elif 'altimeter' in transmission_lower or 'qnh' in transmission_lower:
            return self._provide_altimeter(context)

        # Handle unable/issues
        elif intent == 'unable' or 'unable' in transmission_lower:
            return self._handle_unable(transmission, context)

        # Fallback to LLM
        else:
            return self._use_llm_fallback(
                transmission,
                context,
                "You are a Clearance Delivery controller providing IFR clearances."
            )

    def _provide_clearance(self, context: ATCContext) -> str:
        """
        Provide IFR clearance to aircraft

        Args:
            context: ATC context

        Returns:
            Clearance delivery response
        """
        if not context.flight_plan:
            return "Standby, no flight plan on file"

        # Create formatted components
        callsign = Callsign(context.flight_plan.callsign)
        runway = RunwayDesignation(context.active_runway)
        altimeter = AltimeterSetting(context.altimeter, context.altimeter_unit)

        # Determine departure procedure
        if context.flight_plan.sid:
            departure = f"{context.flight_plan.sid} departure"
        elif context.flight_plan.departure_procedure:
            departure = context.flight_plan.departure_procedure
        else:
            # Default to radar vectors
            departure = "radar vectors"

        # Assign squawk if not already assigned
        if not context.assigned_squawk:
            context.assigned_squawk = context.flight_plan.squawk or self._generate_squawk()

        # Assign cleared altitude
        if not context.cleared_altitude:
            context.cleared_altitude = context.flight_plan.cruise_altitude

        # Format altitude
        altitude_spoken = format_altitude(context.cleared_altitude)

        # Build clearance using standard phraseology
        facility = self._get_facility_name(context.airport_icao)

        clearance = (
            f"{callsign.short_form}, {facility} Delivery, "
            f"cleared to {context.flight_plan.destination_airport} airport, "
            f"{departure}, "
            f"climb and maintain {altitude_spoken}, "
            f"squawk {self._speak_squawk(context.assigned_squawk)}"
        )

        # Add altimeter if not recently given
        clearance += f", {altimeter}"

        # Mark clearance as given
        self.clearance_given = True
        context.clearance_received_time = datetime.now()
        context.awaiting_readback = True

        self.logger.info(f"Clearance issued to {callsign.raw}")

        return clearance

    def _verify_readback(self, readback: str, context: ATCContext) -> str:
        """
        Verify pilot's readback of clearance

        Args:
            readback: Pilot's readback
            context: ATC context

        Returns:
            Verification response
        """
        if not self.clearance_given:
            return "Negative, no clearance issued"

        # Simple validation - check for key elements
        readback_lower = readback.lower()

        errors = []

        # Check destination
        if context.flight_plan and context.flight_plan.destination_airport.lower() not in readback_lower:
            errors.append("destination")

        # Check squawk code
        if context.assigned_squawk:
            squawk_digits = context.assigned_squawk.replace(' ', '')
            if squawk_digits not in readback.replace(' ', ''):
                errors.append("squawk code")

        # Check altitude
        if context.cleared_altitude:
            alt_str = str(context.cleared_altitude)
            if alt_str not in readback and alt_str.replace('000', '') not in readback_lower:
                errors.append("altitude")

        if errors:
            # Incorrect readback
            callsign = Callsign(context.flight_plan.callsign) if context.flight_plan else None
            error_msg = "Negative, "
            if len(errors) == 1:
                error_msg += f"verify {errors[0]}"
            else:
                error_msg += f"verify {', '.join(errors[:-1])} and {errors[-1]}"

            if callsign:
                error_msg = f"{callsign.short_form}, {error_msg}"

            return error_msg
        else:
            # Correct readback
            callsign = Callsign(context.flight_plan.callsign) if context.flight_plan else None
            self.readback_verified = True
            context.awaiting_readback = False

            response = "Readback correct"
            if callsign:
                response = f"{callsign.short_form}, {response}"

            return response

    def _handoff_to_ground(self, context: ATCContext) -> str:
        """
        Hand off aircraft to ground control

        Args:
            context: ATC context

        Returns:
            Handoff instruction
        """
        callsign = Callsign(context.flight_plan.callsign) if context.flight_plan else None

        # Get ground frequency from config
        ground_freq = self._get_ground_frequency(context.airport_icao)

        if ground_freq:
            from .phraseology import format_frequency
            freq_spoken = format_frequency(ground_freq)
            response = f"Contact Ground on {freq_spoken}"
        else:
            response = "Contact Ground"

        if callsign:
            response = f"{callsign.short_form}, {response}"

        self.logger.info(f"Handoff to Ground: {callsign.raw if callsign else 'Unknown'}")

        return response

    def _provide_altimeter(self, context: ATCContext) -> str:
        """
        Provide current altimeter setting

        Args:
            context: ATC context

        Returns:
            Altimeter information
        """
        altimeter = AltimeterSetting(context.altimeter, context.altimeter_unit)
        facility = self._get_facility_name(context.airport_icao)

        return f"{facility} {altimeter}"

    def _handle_unable(self, transmission: str, context: ATCContext) -> str:
        """
        Handle pilot unable to comply

        Args:
            transmission: Pilot transmission
            context: ATC context

        Returns:
            ATC response
        """
        callsign = Callsign(context.flight_plan.callsign) if context.flight_plan else None

        # In real ATC, this would require coordination
        # For MVP, we'll use LLM to handle gracefully
        if self.llm_client:
            return self._use_llm_fallback(
                transmission,
                context,
                "You are a Clearance Delivery controller. The pilot is unable to comply with "
                "the clearance. Provide an alternative or ask what they can accept."
            )
        else:
            response = "Roger, standby for amended clearance"
            if callsign:
                response = f"{callsign.short_form}, {response}"
            return response

    def _is_readback(self, transmission: str) -> bool:
        """
        Check if transmission is a clearance readback

        Args:
            transmission: Pilot transmission

        Returns:
            True if readback detected
        """
        readback_indicators = [
            'cleared to',
            'cleared',
            'squawk',
            'maintain',
            'climb and maintain',
        ]

        return any(indicator in transmission for indicator in readback_indicators)

    def _generate_squawk(self) -> str:
        """
        Generate a squawk code

        Returns:
            4-digit squawk code
        """
        # In production, this would come from a squawk code manager
        # For MVP, generate a simple VFR/IFR code
        import random

        # IFR codes typically in 0-7 range for each digit (octal)
        code = ''.join([str(random.randint(0, 7)) for _ in range(4)])

        # Avoid special codes
        special_codes = ['7500', '7600', '7700', '0000', '1200']
        if code in special_codes:
            code = '1234'  # Safe default

        return code

    def _speak_squawk(self, squawk: str) -> str:
        """
        Convert squawk code to spoken form

        Args:
            squawk: 4-digit squawk code

        Returns:
            Spoken squawk code
        """
        from .phraseology import PhoneticAlphabet

        digits = [PhoneticAlphabet.NUMBERS.get(d, d) for d in squawk]
        return ' '.join(digits)

    def _get_facility_name(self, airport_icao: str) -> str:
        """
        Get facility name from airport code

        Args:
            airport_icao: Airport ICAO code

        Returns:
            Facility name
        """
        # In production, this would come from airport database
        facility_map = {
            'EGLL': 'Heathrow',
            'KJFK': 'Kennedy',
            'KLAX': 'Los Angeles',
            'LFPG': 'Paris',
        }

        return facility_map.get(airport_icao, airport_icao)

    def _get_ground_frequency(self, airport_icao: str) -> Optional[float]:
        """
        Get ground control frequency for airport

        Args:
            airport_icao: Airport ICAO code

        Returns:
            Ground frequency in MHz or None
        """
        # In production, this would come from airport database
        ground_frequencies = {
            'EGLL': 121.700,
            'KJFK': 121.900,
            'KLAX': 121.650,
            'LFPG': 121.750,
        }

        return ground_frequencies.get(airport_icao)

    def on_enter(self, context: ATCContext) -> None:
        """Called when entering clearance delivery phase"""
        super().on_enter(context)
        self.clearance_given = False
        self.readback_verified = False

    def on_exit(self, context: ATCContext) -> None:
        """Called when exiting clearance delivery phase"""
        super().on_exit(context)

        if not self.clearance_given:
            self.logger.warning("Exiting clearance delivery without giving clearance")
