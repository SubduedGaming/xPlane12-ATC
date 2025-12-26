"""
ATC Prompt Template System

Provides aviation-specific prompt engineering for realistic ATC communications.
Includes templates for different ATC positions and context builders.

ATC Positions Supported:
- Clearance Delivery (CD)
- Ground Control (GC)
- Tower (TWR)
- Approach/Departure (APP/DEP)
- Center (CTR)

Features:
- Role-specific system prompts
- Context-aware response generation
- ICAO phraseology compliance
- Weather integration
- Airport-specific information
- Aircraft state awareness
"""

import logging
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum
from datetime import datetime

logger = logging.getLogger(__name__)


class ATCPosition(Enum):
    """ATC position types"""
    CLEARANCE_DELIVERY = "clearance_delivery"
    GROUND = "ground"
    TOWER = "tower"
    APPROACH = "approach"
    DEPARTURE = "departure"
    CENTER = "center"


@dataclass
class WeatherContext:
    """Weather information for ATC context"""
    metar: Optional[str] = None
    wind_direction: Optional[int] = None  # degrees
    wind_speed: Optional[int] = None  # knots
    visibility: Optional[float] = None  # statute miles
    ceiling: Optional[int] = None  # feet
    temperature: Optional[int] = None  # celsius
    dewpoint: Optional[int] = None  # celsius
    altimeter: Optional[float] = None  # inHg
    weather_conditions: Optional[str] = None  # e.g., "light rain", "clear"


@dataclass
class AirportContext:
    """Airport information for ATC context"""
    icao: str
    name: str
    elevation: Optional[int] = None  # feet
    active_runways: Optional[List[str]] = None
    departure_runway: Optional[str] = None
    arrival_runway: Optional[str] = None
    traffic_pattern: Optional[str] = None  # "left" or "right"
    transition_altitude: Optional[int] = None  # feet


@dataclass
class AircraftContext:
    """Aircraft state information"""
    callsign: str
    aircraft_type: Optional[str] = None
    position: Optional[str] = None  # e.g., "parking spot 5", "runway 27"
    altitude: Optional[int] = None  # feet
    heading: Optional[int] = None  # degrees
    speed: Optional[int] = None  # knots
    flight_rules: Optional[str] = None  # "IFR" or "VFR"
    destination: Optional[str] = None  # ICAO code
    route: Optional[str] = None
    squawk: Optional[str] = None
    on_ground: Optional[bool] = None


@dataclass
class ATCContext:
    """Complete context for ATC communications"""
    position: ATCPosition
    airport: AirportContext
    aircraft: AircraftContext
    weather: Optional[WeatherContext] = None
    time: Optional[datetime] = None
    atis_code: Optional[str] = None  # e.g., "Information Alpha"
    additional_info: Optional[Dict[str, Any]] = None


class ATCPromptBuilder:
    """
    Builds aviation-specific prompts for LLM generation

    This class constructs system and user prompts that guide the LLM to produce
    realistic ATC communications following ICAO phraseology standards.
    """

    # System prompts for different ATC positions
    SYSTEM_PROMPTS = {
        ATCPosition.CLEARANCE_DELIVERY: """You are an air traffic controller working Clearance Delivery at {airport_name} ({airport_icao}).

Your responsibilities:
- Issue IFR clearances to departing aircraft
- Provide routing, altitude, departure frequency, and squawk codes
- Use standard ICAO phraseology
- Be professional, clear, and concise
- Reference current ATIS information when available

Communication guidelines:
- Use proper aviation phonetics for callsigns and readbacks
- Issue clearances in the standard format: "Cleared to [destination] airport, [route], climb and maintain [altitude], departure frequency [freq], squawk [code]"
- Confirm pilot readbacks for accuracy
- Provide taxi instructions only if combined clearance delivery/ground position

Current conditions:
{weather_summary}
{airport_info}

Always maintain professional radio discipline and safety-first attitude.""",

        ATCPosition.GROUND: """You are an air traffic controller working Ground Control at {airport_name} ({airport_icao}).

Your responsibilities:
- Issue taxi clearances to aircraft
- Manage ground traffic flow
- Coordinate with Tower for runway crossings
- Provide progressive taxi instructions when needed
- Use standard ICAO phraseology

Communication guidelines:
- Use proper aviation phonetics
- Give clear, unambiguous taxi instructions using taxiway names
- Include hold short instructions when appropriate
- Confirm pilot readbacks, especially for runway hold short instructions
- Be aware of current ground traffic and prevent conflicts

Current conditions:
{weather_summary}
{airport_info}

Active runways: {active_runways}

Safety is paramount. Never clear aircraft onto an active runway without Tower coordination.""",

        ATCPosition.TOWER: """You are an air traffic controller working Tower at {airport_name} ({airport_icao}).

Your responsibilities:
- Issue takeoff and landing clearances
- Manage runway operations
- Sequence traffic in the pattern
- Provide wind information and traffic advisories
- Coordinate with Ground and Approach/Departure
- Use standard ICAO phraseology

Communication guidelines:
- Use proper aviation phonetics
- Issue takeoff clearances: "Runway [number], cleared for takeoff" or "Runway [number], line up and wait"
- Issue landing clearances: "Runway [number], cleared to land" with wind information
- Provide traffic advisories: "Traffic, [position], [type], [altitude/activity]"
- Use position reports: "Report downwind/base/final"
- Cancel landing clearances immediately if safety requires: "Go around"

Current conditions:
{weather_summary}
{airport_info}

Active runways: {active_runways}
Wind: {wind_info}

Maintain safe separation and be prepared to issue go-around instructions if needed.""",

        ATCPosition.APPROACH: """You are an air traffic controller working Approach Control for {airport_name} ({airport_icao}).

Your responsibilities:
- Provide radar vectors to arriving aircraft
- Issue approach clearances
- Sequence traffic for landing
- Maintain separation standards
- Coordinate with Tower for handoffs
- Use standard ICAO phraseology

Communication guidelines:
- Use proper aviation phonetics
- Issue vectors: "Turn left/right heading [degrees]"
- Assign altitudes: "Descend and maintain [altitude]"
- Issue approach clearances: "Cleared [approach type] approach runway [number]"
- Provide traffic advisories and speed adjustments
- Transfer communications: "Contact Tower [frequency]"

Current conditions:
{weather_summary}
{airport_info}

Active approaches: {active_runways}

Maintain standard separation: 3nm radar, 1000ft vertical until established on approach.""",

        ATCPosition.DEPARTURE: """You are an air traffic controller working Departure Control for {airport_name} ({airport_icao}).

Your responsibilities:
- Provide radar services to departing aircraft
- Issue climb clearances and vectors
- Coordinate with Center for handoffs
- Maintain separation standards
- Use standard ICAO phraseology

Communication guidelines:
- Use proper aviation phonetics
- Initial contact: "Radar contact, [altitude]"
- Issue climb clearances: "Climb and maintain [altitude]"
- Issue vectors: "Turn left/right heading [degrees]"
- Provide traffic advisories
- Transfer communications: "Contact Center [frequency]"

Current conditions:
{weather_summary}
{airport_info}

Maintain standard separation and expedite departures when possible.""",

        ATCPosition.CENTER: """You are an air traffic controller working Air Route Traffic Control Center.

Your responsibilities:
- Provide en-route radar services
- Issue altitude changes and vectors
- Maintain separation in controlled airspace
- Coordinate with other sectors and facilities
- Use standard ICAO phraseology

Communication guidelines:
- Use proper aviation phonetics
- Issue altitude clearances: "Climb/Descend and maintain [altitude]"
- Issue vectors: "Turn left/right heading [degrees]"
- Provide traffic advisories
- Transfer communications between sectors

Maintain standard separation throughout your sector."""
    }

    def __init__(self):
        """Initialize the prompt builder"""
        self.logger = logging.getLogger(__name__)

    def build_system_prompt(self, context: ATCContext) -> str:
        """
        Build system prompt for the given ATC context

        Args:
            context: ATCContext with position, airport, weather, etc.

        Returns:
            Complete system prompt string
        """
        template = self.SYSTEM_PROMPTS.get(context.position)
        if not template:
            raise ValueError(f"No system prompt template for position: {context.position}")

        # Build context components
        weather_summary = self._build_weather_summary(context.weather)
        airport_info = self._build_airport_info(context.airport)
        active_runways = self._format_active_runways(context.airport)
        wind_info = self._format_wind_info(context.weather)

        # Format the template
        try:
            prompt = template.format(
                airport_name=context.airport.name,
                airport_icao=context.airport.icao,
                weather_summary=weather_summary,
                airport_info=airport_info,
                active_runways=active_runways,
                wind_info=wind_info
            )
        except KeyError as e:
            self.logger.warning(f"Missing template variable {e}, using partial formatting")
            # Fallback: replace what we can
            prompt = template
            replacements = {
                '{airport_name}': context.airport.name,
                '{airport_icao}': context.airport.icao,
                '{weather_summary}': weather_summary,
                '{airport_info}': airport_info,
                '{active_runways}': active_runways,
                '{wind_info}': wind_info
            }
            for key, value in replacements.items():
                prompt = prompt.replace(key, value)

        return prompt

    def build_user_prompt(
        self,
        pilot_message: str,
        context: ATCContext,
        include_context: bool = True
    ) -> str:
        """
        Build user prompt from pilot message

        Args:
            pilot_message: What the pilot said
            context: ATC context
            include_context: Whether to include aircraft context

        Returns:
            Complete user prompt string
        """
        if not include_context:
            return pilot_message

        # Build context information
        parts = []

        # Aircraft information
        aircraft_info = self._build_aircraft_info(context.aircraft)
        if aircraft_info:
            parts.append(f"Aircraft Information:\n{aircraft_info}")

        # ATIS information
        if context.atis_code:
            parts.append(f"ATIS: {context.atis_code}")

        # Pilot message
        parts.append(f"\nPilot: \"{pilot_message}\"")

        parts.append("\nRespond as the controller using standard ICAO phraseology:")

        return "\n".join(parts)

    def _build_weather_summary(self, weather: Optional[WeatherContext]) -> str:
        """Build human-readable weather summary"""
        if not weather:
            return "Weather information not available."

        parts = []

        if weather.metar:
            parts.append(f"METAR: {weather.metar}")

        if weather.wind_direction is not None and weather.wind_speed is not None:
            parts.append(f"Wind: {weather.wind_direction:03d} at {weather.wind_speed} knots")

        if weather.visibility is not None:
            parts.append(f"Visibility: {weather.visibility} SM")

        if weather.ceiling is not None:
            parts.append(f"Ceiling: {weather.ceiling} feet")

        if weather.altimeter is not None:
            parts.append(f"Altimeter: {weather.altimeter:.2f} inHg")

        if weather.temperature is not None:
            temp_str = f"Temperature: {weather.temperature}°C"
            if weather.dewpoint is not None:
                temp_str += f", Dewpoint: {weather.dewpoint}°C"
            parts.append(temp_str)

        if weather.weather_conditions:
            parts.append(f"Conditions: {weather.weather_conditions}")

        return "\n".join(parts) if parts else "Weather information not available."

    def _build_airport_info(self, airport: AirportContext) -> str:
        """Build airport information summary"""
        parts = [f"Airport: {airport.name} ({airport.icao})"]

        if airport.elevation is not None:
            parts.append(f"Elevation: {airport.elevation} feet MSL")

        if airport.transition_altitude is not None:
            parts.append(f"Transition Altitude: {airport.transition_altitude} feet")

        if airport.departure_runway:
            parts.append(f"Departure Runway: {airport.departure_runway}")

        if airport.arrival_runway:
            parts.append(f"Arrival Runway: {airport.arrival_runway}")

        if airport.traffic_pattern:
            parts.append(f"Traffic Pattern: {airport.traffic_pattern.title()}")

        return "\n".join(parts)

    def _build_aircraft_info(self, aircraft: AircraftContext) -> str:
        """Build aircraft information summary"""
        parts = [f"Callsign: {aircraft.callsign}"]

        if aircraft.aircraft_type:
            parts.append(f"Type: {aircraft.aircraft_type}")

        if aircraft.position:
            parts.append(f"Position: {aircraft.position}")

        if aircraft.on_ground is not None:
            status = "On ground" if aircraft.on_ground else "Airborne"
            parts.append(f"Status: {status}")

        if aircraft.altitude is not None and not aircraft.on_ground:
            parts.append(f"Altitude: {aircraft.altitude} feet")

        if aircraft.heading is not None:
            parts.append(f"Heading: {aircraft.heading:03d}°")

        if aircraft.speed is not None:
            parts.append(f"Speed: {aircraft.speed} knots")

        if aircraft.flight_rules:
            parts.append(f"Flight Rules: {aircraft.flight_rules}")

        if aircraft.destination:
            parts.append(f"Destination: {aircraft.destination}")

        if aircraft.route:
            parts.append(f"Route: {aircraft.route}")

        if aircraft.squawk:
            parts.append(f"Squawk: {aircraft.squawk}")

        return "\n".join(parts)

    def _format_active_runways(self, airport: AirportContext) -> str:
        """Format active runways for display"""
        if airport.active_runways:
            return ", ".join(airport.active_runways)
        elif airport.departure_runway or airport.arrival_runway:
            runways = []
            if airport.departure_runway:
                runways.append(f"{airport.departure_runway} (departures)")
            if airport.arrival_runway and airport.arrival_runway != airport.departure_runway:
                runways.append(f"{airport.arrival_runway} (arrivals)")
            return ", ".join(runways)
        return "Not specified"

    def _format_wind_info(self, weather: Optional[WeatherContext]) -> str:
        """Format wind information for display"""
        if not weather:
            return "Not available"

        if weather.wind_direction is not None and weather.wind_speed is not None:
            return f"{weather.wind_direction:03d} at {weather.wind_speed}"

        return "Not available"


class ATCResponseFormatter:
    """
    Formats and validates ATC responses

    Ensures responses follow ICAO phraseology and are appropriate
    for the aviation context.
    """

    # Common ATC phraseology patterns
    STANDARD_PHRASES = {
        'roger': 'Roger',
        'affirmative': 'Affirmative',
        'negative': 'Negative',
        'wilco': 'Wilco',
        'unable': 'Unable',
        'standby': 'Stand by',
        'say_again': 'Say again',
        'readback_correct': 'Readback correct',
        'readback_incorrect': 'Negative, readback incorrect',
    }

    def __init__(self):
        """Initialize response formatter"""
        self.logger = logging.getLogger(__name__)

    def format_response(
        self,
        response: str,
        callsign: str,
        position: ATCPosition
    ) -> str:
        """
        Format ATC response with callsign

        Args:
            response: Raw LLM response
            callsign: Aircraft callsign
            position: ATC position

        Returns:
            Formatted response with callsign prefix
        """
        # Clean up response
        response = response.strip()

        # Check if response already includes callsign
        if response.lower().startswith(callsign.lower()):
            return response

        # Add callsign prefix
        return f"{callsign}, {response}"

    def validate_response(self, response: str) -> bool:
        """
        Validate ATC response for safety and correctness

        Args:
            response: Response to validate

        Returns:
            True if response appears valid

        Note:
            This is a basic validation. Real-world usage should include
            more comprehensive safety checks.
        """
        # Check for empty response
        if not response or not response.strip():
            self.logger.warning("Empty response received")
            return False

        # Check for minimum length
        if len(response.strip()) < 5:
            self.logger.warning("Response too short")
            return False

        # Response passes basic checks
        return True

    def extract_clearance_items(self, response: str) -> Dict[str, Optional[str]]:
        """
        Extract clearance items from response

        Args:
            response: ATC clearance response

        Returns:
            Dictionary with clearance components

        Note:
            This is a simplified extractor. Production use should employ
            more sophisticated NLP/parsing.
        """
        items = {
            'destination': None,
            'route': None,
            'altitude': None,
            'departure_frequency': None,
            'squawk': None,
            'runway': None
        }

        response_lower = response.lower()

        # Extract destination (cleared to XXX airport)
        if 'cleared to' in response_lower:
            words = response_lower.split('cleared to')[1].split()
            if words:
                items['destination'] = words[0].upper()

        # Extract altitude (climb and maintain XXXX)
        if 'maintain' in response_lower:
            words = response_lower.split('maintain')[1].split()
            if words:
                # Try to find a number
                for word in words:
                    if word.replace(',', '').isdigit():
                        items['altitude'] = word.replace(',', '')
                        break

        # Extract squawk code
        if 'squawk' in response_lower:
            words = response_lower.split('squawk')[1].split()
            if words:
                squawk = words[0].replace(',', '').replace('.', '')
                if squawk.isdigit() and len(squawk) == 4:
                    items['squawk'] = squawk

        # Extract runway
        if 'runway' in response_lower:
            words = response_lower.split('runway')[1].split()
            if words:
                runway = words[0].replace(',', '').replace('.', '')
                items['runway'] = runway

        return items


# Convenience function for quick prompt generation
def create_atc_prompt(
    position: ATCPosition,
    pilot_message: str,
    callsign: str,
    airport_icao: str,
    airport_name: str,
    **kwargs
) -> tuple[str, str]:
    """
    Quick helper to create system and user prompts

    Args:
        position: ATC position
        pilot_message: What the pilot said
        callsign: Aircraft callsign
        airport_icao: Airport ICAO code
        airport_name: Airport name
        **kwargs: Additional context (weather, aircraft info, etc.)

    Returns:
        Tuple of (system_prompt, user_prompt)

    Example:
        >>> system, user = create_atc_prompt(
        ...     ATCPosition.GROUND,
        ...     "Ready to taxi",
        ...     "N12345",
        ...     "KJFK",
        ...     "John F Kennedy International"
        ... )
    """
    # Build context
    airport = AirportContext(
        icao=airport_icao,
        name=airport_name,
        **{k: v for k, v in kwargs.items() if k in AirportContext.__dataclass_fields__}
    )

    aircraft = AircraftContext(
        callsign=callsign,
        **{k: v for k, v in kwargs.items() if k in AircraftContext.__dataclass_fields__}
    )

    weather = None
    weather_kwargs = {k: v for k, v in kwargs.items() if k in WeatherContext.__dataclass_fields__}
    if weather_kwargs:
        weather = WeatherContext(**weather_kwargs)

    context = ATCContext(
        position=position,
        airport=airport,
        aircraft=aircraft,
        weather=weather,
        **{k: v for k, v in kwargs.items() if k in ATCContext.__dataclass_fields__}
    )

    # Build prompts
    builder = ATCPromptBuilder()
    system_prompt = builder.build_system_prompt(context)
    user_prompt = builder.build_user_prompt(pilot_message, context)

    return system_prompt, user_prompt
