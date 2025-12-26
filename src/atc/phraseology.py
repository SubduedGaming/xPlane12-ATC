"""
ATC Phraseology Validator and Formatter

This module provides utilities for validating and formatting ATC communications
according to ICAO/FAA standard phraseology.
"""

import re
from typing import Dict, Optional, List, Tuple
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class PhoneticAlphabet:
    """ICAO Phonetic Alphabet"""

    ALPHABET = {
        'A': 'Alpha', 'B': 'Bravo', 'C': 'Charlie', 'D': 'Delta',
        'E': 'Echo', 'F': 'Foxtrot', 'G': 'Golf', 'H': 'Hotel',
        'I': 'India', 'J': 'Juliett', 'K': 'Kilo', 'L': 'Lima',
        'M': 'Mike', 'N': 'November', 'O': 'Oscar', 'P': 'Papa',
        'Q': 'Quebec', 'R': 'Romeo', 'S': 'Sierra', 'T': 'Tango',
        'U': 'Uniform', 'V': 'Victor', 'W': 'Whiskey', 'X': 'X-ray',
        'Y': 'Yankee', 'Z': 'Zulu'
    }

    NUMBERS = {
        '0': 'Zero', '1': 'One', '2': 'Two', '3': 'Tree',
        '4': 'Fower', '5': 'Fife', '6': 'Six', '7': 'Seven',
        '8': 'Ait', '9': 'Niner'
    }

    @classmethod
    def spell(cls, text: str) -> str:
        """Convert text to phonetic alphabet"""
        result = []
        for char in text.upper():
            if char in cls.ALPHABET:
                result.append(cls.ALPHABET[char])
            elif char in cls.NUMBERS:
                result.append(cls.NUMBERS[char])
            elif char == ' ':
                result.append(' ')
        return ' '.join(result)


class CallsignType(Enum):
    """Types of aircraft callsigns"""
    CIVIL_REGISTRATION = "civil"  # N12345, G-ABCD
    AIRLINE = "airline"  # AAL123, BAW456
    MILITARY = "military"  # REACH123, BLADE12
    GENERAL_AVIATION = "ga"  # Cessna 12345


class Callsign:
    """Aircraft callsign handler"""

    # Common airline ICAO codes and their radiotelephony names
    AIRLINE_CODES = {
        'AAL': 'American',
        'UAL': 'United',
        'DAL': 'Delta',
        'SWA': 'Southwest',
        'BAW': 'Speedbird',
        'AFR': 'Air France',
        'DLH': 'Lufthansa',
        'KLM': 'KLM',
        'RYR': 'Ryanair',
        'EZY': 'easyJet',
        'UAE': 'Emirates',
    }

    # Aircraft type codes for GA callsigns
    AIRCRAFT_TYPES = {
        'C172': 'Cessna One Seventy Two',
        'C152': 'Cessna One Fifty Two',
        'C182': 'Cessna One Eighty Two',
        'PA28': 'Piper Cherokee',
        'PA32': 'Piper Saratoga',
        'SR22': 'Cirrus',
        'B738': 'Boeing Seven Thirty Seven',
        'A320': 'Airbus Three Twenty',
        'A380': 'Airbus Three Eighty',
    }

    def __init__(self, callsign: str):
        """
        Initialize callsign

        Args:
            callsign: Aircraft callsign (e.g., "N12345", "AAL123")
        """
        self.raw = callsign.strip().upper()
        self.type = self._detect_type()
        self.full_form = self._generate_full_form()
        self.short_form = self._generate_short_form()

    def _detect_type(self) -> CallsignType:
        """Detect the type of callsign"""
        # Check if it's an airline callsign (3 letters + numbers)
        if re.match(r'^[A-Z]{3}\d+[A-Z]?$', self.raw):
            return CallsignType.AIRLINE

        # Check if it's a US registration (N + numbers/letters)
        if re.match(r'^N\d+[A-Z]*$', self.raw):
            return CallsignType.CIVIL_REGISTRATION

        # Check if it's UK registration (G- prefix)
        if re.match(r'^G-[A-Z]{4}$', self.raw):
            return CallsignType.CIVIL_REGISTRATION

        # Military callsigns (all caps words + numbers)
        if re.match(r'^[A-Z]+\d+$', self.raw) and len(self.raw) > 5:
            return CallsignType.MILITARY

        return CallsignType.GENERAL_AVIATION

    def _generate_full_form(self) -> str:
        """Generate full radiotelephony form"""
        if self.type == CallsignType.AIRLINE:
            # Extract airline code and flight number
            airline_code = self.raw[:3]
            flight_number = self.raw[3:]

            airline_name = self.AIRLINE_CODES.get(airline_code, airline_code)

            # Convert flight number to individual digits
            number_parts = []
            for char in flight_number:
                if char.isdigit():
                    number_parts.append(PhoneticAlphabet.NUMBERS.get(char, char))
                else:
                    number_parts.append(PhoneticAlphabet.ALPHABET.get(char, char))

            return f"{airline_name} {' '.join(number_parts)}"

        elif self.type == CallsignType.CIVIL_REGISTRATION:
            # Convert each character to phonetic
            parts = []
            for char in self.raw:
                if char == '-':
                    parts.append('dash')
                elif char.isdigit():
                    parts.append(PhoneticAlphabet.NUMBERS.get(char, char))
                else:
                    parts.append(PhoneticAlphabet.ALPHABET.get(char, char))
            return ' '.join(parts)

        else:
            # Default: just say each character/number
            return ' '.join(list(self.raw))

    def _generate_short_form(self) -> str:
        """Generate abbreviated form (used after initial contact)"""
        if self.type == CallsignType.AIRLINE:
            airline_code = self.raw[:3]
            flight_number = self.raw[3:]
            airline_name = self.AIRLINE_CODES.get(airline_code, airline_code)

            # Use last 2-3 digits for short form
            if len(flight_number) >= 3:
                short_number = flight_number[-2:]
            else:
                short_number = flight_number

            number_spoken = ' '.join([PhoneticAlphabet.NUMBERS.get(d, d) for d in short_number])
            return f"{airline_name} {number_spoken}"

        elif self.type == CallsignType.CIVIL_REGISTRATION:
            # Use last 3 characters for N-numbers
            if self.raw.startswith('N') and len(self.raw) > 3:
                short = self.raw[-3:]
                parts = [PhoneticAlphabet.ALPHABET.get(c, PhoneticAlphabet.NUMBERS.get(c, c))
                        for c in short]
                return ' '.join(parts)

            # For G- registrations, use last 2 letters
            if self.raw.startswith('G-') and len(self.raw) == 6:
                short = self.raw[-2:]
                parts = [PhoneticAlphabet.ALPHABET.get(c, c) for c in short]
                return ' '.join(parts)

        return self.full_form

    def __str__(self) -> str:
        """String representation (full form)"""
        return self.full_form

    def __repr__(self) -> str:
        return f"Callsign('{self.raw}', type={self.type.value})"


class RunwayDesignation:
    """Runway designation handler"""

    def __init__(self, runway: str):
        """
        Initialize runway designation

        Args:
            runway: Runway identifier (e.g., "27L", "09R", "33")
        """
        self.raw = runway.strip().upper()
        self.number = self._extract_number()
        self.position = self._extract_position()
        self.spoken = self._generate_spoken()

    def _extract_number(self) -> str:
        """Extract runway number"""
        match = re.match(r'^(\d{2})', self.raw)
        return match.group(1) if match else self.raw

    def _extract_position(self) -> Optional[str]:
        """Extract runway position (L, R, C)"""
        match = re.search(r'[LRC]$', self.raw)
        return match.group(0) if match else None

    def _generate_spoken(self) -> str:
        """Generate spoken form of runway designation"""
        # Convert number to individual digits
        digits = [PhoneticAlphabet.NUMBERS.get(d, d) for d in self.number]
        spoken_number = ' '.join(digits)

        # Add position if present
        position_map = {'L': 'Left', 'R': 'Right', 'C': 'Center'}
        if self.position:
            spoken_position = position_map.get(self.position, '')
            return f"{spoken_number} {spoken_position}".strip()

        return spoken_number

    def __str__(self) -> str:
        return self.spoken

    def __repr__(self) -> str:
        return f"Runway('{self.raw}')"


class AltimeterSetting:
    """QNH/Altimeter setting handler"""

    def __init__(self, qnh: float, unit: str = "inHg"):
        """
        Initialize altimeter setting

        Args:
            qnh: Altimeter setting value
            unit: Unit (inHg or hPa/mb)
        """
        self.value = qnh
        self.unit = unit.lower()
        self.spoken = self._generate_spoken()

    def _generate_spoken(self) -> str:
        """Generate spoken form of altimeter setting"""
        if self.unit == "inhg":
            # US style: "altimeter two niner niner two"
            # Convert to string and remove decimal
            value_str = f"{self.value:.2f}".replace('.', '')
            digits = [PhoneticAlphabet.NUMBERS.get(d, d) for d in value_str]
            return f"altimeter {' '.join(digits)}"

        else:  # hPa or mb
            # ICAO style: "QNH one zero one three"
            value_str = f"{int(self.value):04d}"
            digits = [PhoneticAlphabet.NUMBERS.get(d, d) for d in value_str]
            return f"QNH {' '.join(digits)}"

    def __str__(self) -> str:
        return self.spoken

    def __repr__(self) -> str:
        return f"QNH({self.value} {self.unit})"


class ATCPhrase:
    """Standard ATC phrases and templates"""

    # Common ATC phrases
    ACKNOWLEDGEMENTS = [
        "Roger",
        "Wilco",
        "Affirmative",
        "Negative",
        "Unable",
        "Standby"
    ]

    # Clearance delivery phrases
    CLEARANCE_DELIVERY = {
        'greeting': [
            "{facility} Delivery, good {time_of_day}",
            "{facility} Delivery"
        ],
        'clearance': [
            "{callsign}, {facility} Delivery, cleared to {destination} airport via {departure}, "
            "maintain {altitude}, squawk {squawk}",
            "{callsign}, cleared to {destination}, {departure} departure, maintain {altitude}, squawk {squawk}"
        ],
        'readback': [
            "{callsign}, readback correct",
            "Readback correct, {callsign}",
            "Affirmative, {callsign}"
        ]
    }

    # Ground control phrases
    GROUND = {
        'taxi': [
            "{callsign}, taxi to runway {runway} via {taxiway}",
            "{callsign}, taxi runway {runway}, hold short {intersection}",
            "{callsign}, continue on {taxiway}, hold short runway {runway}"
        ],
        'hold': [
            "{callsign}, hold short runway {runway}",
            "{callsign}, hold position",
            "{callsign}, hold short {intersection}"
        ],
        'cross': [
            "{callsign}, cross runway {runway}",
            "{callsign}, cross runway {runway} at {taxiway}"
        ]
    }

    # Tower phrases
    TOWER = {
        'lineup': [
            "{callsign}, runway {runway}, line up and wait",
            "{callsign}, line up and wait runway {runway}"
        ],
        'takeoff': [
            "{callsign}, runway {runway}, cleared for takeoff",
            "{callsign}, cleared for takeoff runway {runway}, wind {wind}"
        ],
        'landing': [
            "{callsign}, runway {runway}, cleared to land",
            "{callsign}, cleared to land runway {runway}, wind {wind}"
        ],
        'go_around': [
            "{callsign}, go around, I say again, go around",
            "All aircraft, go around, go around"
        ]
    }

    # Departure phrases
    DEPARTURE = {
        'contact': [
            "{callsign}, contact {facility} on {frequency}",
            "{callsign}, frequency change approved, contact {facility} {frequency}"
        ],
        'climb': [
            "{callsign}, climb and maintain {altitude}",
            "{callsign}, climb to {altitude}"
        ],
        'turn': [
            "{callsign}, turn {direction} heading {heading}",
            "{callsign}, fly heading {heading}"
        ]
    }

    @classmethod
    def format(cls, category: str, phrase_type: str, **kwargs) -> Optional[str]:
        """
        Format an ATC phrase with parameters

        Args:
            category: Phrase category (clearance_delivery, ground, tower, departure)
            phrase_type: Type of phrase within category
            **kwargs: Parameters to fill in the template

        Returns:
            Formatted phrase or None if not found
        """
        # Get category phrases
        category_upper = category.upper()
        if hasattr(cls, category_upper):
            phrases = getattr(cls, category_upper)
        else:
            logger.warning(f"Unknown phrase category: {category}")
            return None

        # Get phrase templates
        templates = phrases.get(phrase_type)
        if not templates:
            logger.warning(f"Unknown phrase type '{phrase_type}' in category '{category}'")
            return None

        # Use first template (can be randomized later)
        template = templates[0] if isinstance(templates, list) else templates

        try:
            # Format the template
            return template.format(**kwargs)
        except KeyError as e:
            logger.error(f"Missing parameter for phrase template: {e}")
            return None


class PhraseologyValidator:
    """Validates pilot transmissions for proper phraseology"""

    # Common pilot phrases that should be recognized
    PILOT_PATTERNS = {
        'request_clearance': r'(?:request|ready for)\s+(?:IFR\s+)?clearance',
        'request_taxi': r'(?:request|ready to)\s+taxi',
        'ready_takeoff': r'ready\s+(?:for\s+)?(?:takeoff|departure)',
        'holding_short': r'holding\s+short',
        'readback': r'(?:cleared|taxi|cross|hold)',
        'wilco': r'wilco',
        'roger': r'roger',
        'unable': r'unable',
    }

    @classmethod
    def extract_intent(cls, transmission: str) -> Tuple[Optional[str], Dict[str, str]]:
        """
        Extract intent from pilot transmission

        Args:
            transmission: Pilot's radio transmission

        Returns:
            Tuple of (intent, extracted_data)
        """
        transmission = transmission.lower().strip()

        # Check against known patterns
        for intent, pattern in cls.PILOT_PATTERNS.items():
            if re.search(pattern, transmission, re.IGNORECASE):
                # Extract additional data
                data = {}

                # Try to extract callsign (usually at start)
                callsign_match = re.match(r'^([A-Z0-9-]+)', transmission.upper())
                if callsign_match:
                    data['callsign'] = callsign_match.group(1)

                return intent, data

        return None, {}

    @classmethod
    def validate_readback(cls, original: str, readback: str) -> Tuple[bool, List[str]]:
        """
        Validate pilot readback against ATC instruction

        Args:
            original: Original ATC instruction
            readback: Pilot's readback

        Returns:
            Tuple of (is_valid, list of errors/differences)
        """
        errors = []

        # Extract key elements from both transmissions
        def extract_numbers(text: str) -> List[str]:
            return re.findall(r'\d+', text)

        def extract_runway(text: str) -> Optional[str]:
            match = re.search(r'runway\s+(\d{2}[LRC]?)', text, re.IGNORECASE)
            return match.group(1).upper() if match else None

        def extract_altitude(text: str) -> Optional[str]:
            match = re.search(r'(?:maintain|climb to|descend to)\s+(\d+)', text, re.IGNORECASE)
            return match.group(1) if match else None

        # Check runway
        orig_runway = extract_runway(original)
        read_runway = extract_runway(readback)
        if orig_runway and read_runway and orig_runway != read_runway:
            errors.append(f"Runway mismatch: expected {orig_runway}, got {read_runway}")

        # Check altitude
        orig_alt = extract_altitude(original)
        read_alt = extract_altitude(readback)
        if orig_alt and read_alt and orig_alt != read_alt:
            errors.append(f"Altitude mismatch: expected {orig_alt}, got {read_alt}")

        # More validation can be added here

        return len(errors) == 0, errors


# Utility functions
def format_altitude(altitude: int, unit: str = "feet") -> str:
    """
    Format altitude for radio transmission

    Args:
        altitude: Altitude value
        unit: Unit (feet or meters)

    Returns:
        Spoken altitude
    """
    if unit == "feet":
        # Altitudes are spoken in thousands and hundreds
        if altitude >= 10000:
            thousands = altitude // 1000
            hundreds = (altitude % 1000) // 100
            if hundreds == 0:
                return f"{PhoneticAlphabet.NUMBERS.get(str(thousands//10), '')} {PhoneticAlphabet.NUMBERS.get(str(thousands%10), '')} thousand"
            else:
                return f"{thousands} thousand {hundreds} hundred"
        else:
            thousands = altitude // 1000
            hundreds = (altitude % 1000) // 100
            parts = []
            if thousands > 0:
                parts.append(f"{PhoneticAlphabet.NUMBERS.get(str(thousands), '')} thousand")
            if hundreds > 0:
                parts.append(f"{PhoneticAlphabet.NUMBERS.get(str(hundreds), '')} hundred")
            return ' '.join(parts) if parts else "zero"
    else:
        # Meters - typically spoken in full
        return str(altitude)


def format_heading(heading: int) -> str:
    """
    Format heading for radio transmission

    Args:
        heading: Heading in degrees (0-359)

    Returns:
        Spoken heading
    """
    # Pad to 3 digits
    heading_str = f"{heading:03d}"
    digits = [PhoneticAlphabet.NUMBERS.get(d, d) for d in heading_str]
    return ' '.join(digits)


def format_frequency(frequency: float) -> str:
    """
    Format radio frequency for transmission

    Args:
        frequency: Frequency in MHz

    Returns:
        Spoken frequency
    """
    # Convert to string with 3 decimal places
    freq_str = f"{frequency:.3f}".replace('.', ' decimal ')

    # Convert each digit
    result = []
    for char in freq_str.split():
        if char == 'decimal':
            result.append('decimal')
        else:
            for digit in char:
                result.append(PhoneticAlphabet.NUMBERS.get(digit, digit))

    return ' '.join(result)


def get_time_of_day() -> str:
    """Get current time of day for greetings"""
    from datetime import datetime
    hour = datetime.now().hour

    if 5 <= hour < 12:
        return "morning"
    elif 12 <= hour < 18:
        return "afternoon"
    else:
        return "evening"
