"""
Database query functions for airport data retrieval.

This module provides high-level functions to query airport information,
runways, taxiways, frequencies, and procedures from the database.
"""

from typing import Dict, List, Optional, Tuple

from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from .models import Airport, Frequency, Procedure, Runway, Taxiway


class AirportDataManager:
    """Manager class for querying airport data from the database."""

    def __init__(self, session: Session):
        """Initialize the data manager with a database session.

        Args:
            session: SQLAlchemy session instance
        """
        self.session = session

    # ==================== Airport Queries ====================

    def get_airport_by_icao(self, icao: str) -> Optional[Airport]:
        """Get airport by ICAO code.

        Args:
            icao: 4-letter ICAO code (e.g., "EGLL")

        Returns:
            Airport object or None if not found
        """
        return self.session.query(Airport).filter(Airport.icao == icao.upper()).first()

    def get_airport_by_iata(self, iata: str) -> Optional[Airport]:
        """Get airport by IATA code.

        Args:
            iata: 3-letter IATA code (e.g., "LHR")

        Returns:
            Airport object or None if not found
        """
        return self.session.query(Airport).filter(Airport.iata == iata.upper()).first()

    def get_all_airports(self) -> List[Airport]:
        """Get all airports in the database.

        Returns:
            List of Airport objects
        """
        return self.session.query(Airport).order_by(Airport.icao).all()

    def search_airports_by_name(self, name: str) -> List[Airport]:
        """Search airports by name (case-insensitive).

        Args:
            name: Full or partial airport name

        Returns:
            List of matching Airport objects
        """
        search_term = f"%{name}%"
        return (
            self.session.query(Airport)
            .filter(Airport.name.ilike(search_term))
            .order_by(Airport.name)
            .all()
        )

    def get_airports_by_country(self, country: str) -> List[Airport]:
        """Get all airports in a specific country.

        Args:
            country: Country name

        Returns:
            List of Airport objects
        """
        return (
            self.session.query(Airport)
            .filter(Airport.country == country)
            .order_by(Airport.icao)
            .all()
        )

    def get_airport_coordinates(self, icao: str) -> Optional[Tuple[float, float, int]]:
        """Get airport coordinates and elevation.

        Args:
            icao: 4-letter ICAO code

        Returns:
            Tuple of (latitude, longitude, elevation_ft) or None
        """
        airport = self.get_airport_by_icao(icao)
        if airport:
            return (airport.latitude, airport.longitude, airport.elevation_ft)
        return None

    # ==================== Runway Queries ====================

    def get_runways(self, icao: str) -> List[Runway]:
        """Get all runways for an airport.

        Args:
            icao: 4-letter ICAO code

        Returns:
            List of Runway objects
        """
        airport = self.get_airport_by_icao(icao)
        if not airport:
            return []
        return (
            self.session.query(Runway)
            .filter(Runway.airport_id == airport.id)
            .order_by(Runway.designation)
            .all()
        )

    def get_runway_by_designation(self, icao: str, designation: str) -> Optional[Runway]:
        """Get a specific runway by designation.

        Args:
            icao: 4-letter ICAO code
            designation: Runway designation (e.g., "09L", "27R")

        Returns:
            Runway object or None
        """
        airport = self.get_airport_by_icao(icao)
        if not airport:
            return None
        return (
            self.session.query(Runway)
            .filter(
                and_(
                    Runway.airport_id == airport.id,
                    Runway.designation == designation.upper(),
                )
            )
            .first()
        )

    def get_active_runways(self, icao: str, wind_direction: Optional[int] = None) -> List[Runway]:
        """Get active runways based on wind direction.

        Args:
            icao: 4-letter ICAO code
            wind_direction: Wind direction in degrees (optional)

        Returns:
            List of Runway objects (all runways if wind_direction not provided)
        """
        runways = self.get_runways(icao)

        if wind_direction is None:
            return runways

        # Select runways based on wind direction
        # Prefer runways within 90 degrees of wind direction
        active_runways = []
        for runway in runways:
            heading_diff = abs(runway.heading - wind_direction)
            # Normalize to 0-180 range
            if heading_diff > 180:
                heading_diff = 360 - heading_diff

            if heading_diff <= 90:
                active_runways.append(runway)

        return active_runways

    def get_ils_runways(self, icao: str) -> List[Runway]:
        """Get all runways with ILS at an airport.

        Args:
            icao: 4-letter ICAO code

        Returns:
            List of Runway objects with ILS
        """
        airport = self.get_airport_by_icao(icao)
        if not airport:
            return []
        return (
            self.session.query(Runway)
            .filter(and_(Runway.airport_id == airport.id, Runway.has_ils == True))
            .order_by(Runway.designation)
            .all()
        )

    def get_reciprocal_runway(self, icao: str, designation: str) -> Optional[Runway]:
        """Get the reciprocal runway for a given runway.

        Args:
            icao: 4-letter ICAO code
            designation: Runway designation (e.g., "09L")

        Returns:
            Reciprocal Runway object or None
        """
        # Parse designation to get number and suffix
        runway_num = int(designation[:2])
        suffix = designation[2:] if len(designation) > 2 else ""

        # Calculate reciprocal number
        recip_num = (runway_num + 18) % 36
        if recip_num == 0:
            recip_num = 36

        # Flip suffix (L <-> R, C stays C)
        suffix_map = {"L": "R", "R": "L", "C": "C", "": ""}
        recip_suffix = suffix_map.get(suffix, "")

        recip_designation = f"{recip_num:02d}{recip_suffix}"
        return self.get_runway_by_designation(icao, recip_designation)

    # ==================== Taxiway Queries ====================

    def get_taxiways(self, icao: str) -> List[Taxiway]:
        """Get all taxiways for an airport.

        Args:
            icao: 4-letter ICAO code

        Returns:
            List of Taxiway objects
        """
        airport = self.get_airport_by_icao(icao)
        if not airport:
            return []
        return (
            self.session.query(Taxiway)
            .filter(Taxiway.airport_id == airport.id)
            .order_by(Taxiway.name)
            .all()
        )

    def get_taxiway_by_name(self, icao: str, name: str) -> Optional[Taxiway]:
        """Get a specific taxiway by name.

        Args:
            icao: 4-letter ICAO code
            name: Taxiway name (e.g., "A", "B")

        Returns:
            Taxiway object or None
        """
        airport = self.get_airport_by_icao(icao)
        if not airport:
            return None
        return (
            self.session.query(Taxiway)
            .filter(
                and_(
                    Taxiway.airport_id == airport.id,
                    Taxiway.name == name.upper(),
                )
            )
            .first()
        )

    def get_taxiway_routes(self, icao: str, from_point: str, to_point: str) -> List[Taxiway]:
        """Get taxiway routes between two points.

        Args:
            icao: 4-letter ICAO code
            from_point: Starting point (runway or area)
            to_point: Destination point

        Returns:
            List of Taxiway objects that connect the points
        """
        airport = self.get_airport_by_icao(icao)
        if not airport:
            return []

        return (
            self.session.query(Taxiway)
            .filter(
                and_(
                    Taxiway.airport_id == airport.id,
                    or_(
                        and_(
                            Taxiway.connects_from.ilike(f"%{from_point}%"),
                            Taxiway.connects_to.ilike(f"%{to_point}%"),
                        ),
                        and_(
                            Taxiway.connects_from.ilike(f"%{to_point}%"),
                            Taxiway.connects_to.ilike(f"%{from_point}%"),
                        ),
                    ),
                )
            )
            .all()
        )

    # ==================== Frequency Queries ====================

    def get_frequencies(self, icao: str) -> List[Frequency]:
        """Get all frequencies for an airport.

        Args:
            icao: 4-letter ICAO code

        Returns:
            List of Frequency objects
        """
        airport = self.get_airport_by_icao(icao)
        if not airport:
            return []
        return (
            self.session.query(Frequency)
            .filter(Frequency.airport_id == airport.id)
            .order_by(Frequency.type, Frequency.frequency)
            .all()
        )

    def get_frequency_by_type(self, icao: str, freq_type: str) -> List[Frequency]:
        """Get frequencies by type.

        Args:
            icao: 4-letter ICAO code
            freq_type: Frequency type (e.g., "TOWER", "GROUND", "ATIS")

        Returns:
            List of Frequency objects matching the type
        """
        airport = self.get_airport_by_icao(icao)
        if not airport:
            return []
        return (
            self.session.query(Frequency)
            .filter(
                and_(
                    Frequency.airport_id == airport.id,
                    Frequency.type == freq_type.upper(),
                )
            )
            .order_by(Frequency.frequency)
            .all()
        )

    def get_tower_frequency(self, icao: str) -> Optional[float]:
        """Get the primary tower frequency.

        Args:
            icao: 4-letter ICAO code

        Returns:
            Tower frequency or None
        """
        freqs = self.get_frequency_by_type(icao, "TOWER")
        return freqs[0].frequency if freqs else None

    def get_ground_frequency(self, icao: str) -> Optional[float]:
        """Get the primary ground frequency.

        Args:
            icao: 4-letter ICAO code

        Returns:
            Ground frequency or None
        """
        freqs = self.get_frequency_by_type(icao, "GROUND")
        return freqs[0].frequency if freqs else None

    def get_atis_frequency(self, icao: str) -> Optional[float]:
        """Get the primary ATIS frequency.

        Args:
            icao: 4-letter ICAO code

        Returns:
            ATIS frequency or None
        """
        freqs = self.get_frequency_by_type(icao, "ATIS")
        return freqs[0].frequency if freqs else None

    def get_all_frequencies_dict(self, icao: str) -> Dict[str, List[Dict]]:
        """Get all frequencies organized by type.

        Args:
            icao: 4-letter ICAO code

        Returns:
            Dictionary with frequency types as keys and lists of frequency details as values
        """
        frequencies = self.get_frequencies(icao)
        freq_dict = {}

        for freq in frequencies:
            if freq.type not in freq_dict:
                freq_dict[freq.type] = []

            freq_dict[freq.type].append(
                {
                    "frequency": freq.frequency,
                    "callsign": freq.callsign,
                    "designation": freq.designation,
                    "notes": freq.notes,
                }
            )

        return freq_dict

    # ==================== Procedure Queries ====================

    def get_procedures(self, icao: str) -> List[Procedure]:
        """Get all procedures for an airport.

        Args:
            icao: 4-letter ICAO code

        Returns:
            List of Procedure objects
        """
        airport = self.get_airport_by_icao(icao)
        if not airport:
            return []
        return (
            self.session.query(Procedure)
            .filter(Procedure.airport_id == airport.id)
            .order_by(Procedure.type, Procedure.name)
            .all()
        )

    def get_procedures_by_type(self, icao: str, proc_type: str) -> List[Procedure]:
        """Get procedures by type.

        Args:
            icao: 4-letter ICAO code
            proc_type: Procedure type (e.g., "SID", "STAR", "APPROACH")

        Returns:
            List of Procedure objects
        """
        airport = self.get_airport_by_icao(icao)
        if not airport:
            return []
        return (
            self.session.query(Procedure)
            .filter(
                and_(
                    Procedure.airport_id == airport.id,
                    Procedure.type == proc_type.upper(),
                )
            )
            .order_by(Procedure.name)
            .all()
        )

    def get_sids(self, icao: str, runway: Optional[str] = None) -> List[Procedure]:
        """Get Standard Instrument Departures.

        Args:
            icao: 4-letter ICAO code
            runway: Specific runway (optional)

        Returns:
            List of SID Procedure objects
        """
        airport = self.get_airport_by_icao(icao)
        if not airport:
            return []

        query = self.session.query(Procedure).filter(
            and_(Procedure.airport_id == airport.id, Procedure.type == "SID")
        )

        if runway:
            query = query.filter(
                or_(
                    Procedure.runway == runway.upper(),
                    Procedure.runway == "ALL",
                )
            )

        return query.order_by(Procedure.name).all()

    def get_stars(self, icao: str, runway: Optional[str] = None) -> List[Procedure]:
        """Get Standard Terminal Arrival Routes.

        Args:
            icao: 4-letter ICAO code
            runway: Specific runway (optional)

        Returns:
            List of STAR Procedure objects
        """
        airport = self.get_airport_by_icao(icao)
        if not airport:
            return []

        query = self.session.query(Procedure).filter(
            and_(Procedure.airport_id == airport.id, Procedure.type == "STAR")
        )

        if runway:
            query = query.filter(
                or_(
                    Procedure.runway == runway.upper(),
                    Procedure.runway == "ALL",
                )
            )

        return query.order_by(Procedure.name).all()

    # ==================== Composite Queries ====================

    def get_airport_complete_data(self, icao: str) -> Optional[Dict]:
        """Get complete airport data including runways, taxiways, frequencies, and procedures.

        Args:
            icao: 4-letter ICAO code

        Returns:
            Dictionary with all airport data or None if airport not found
        """
        airport = self.get_airport_by_icao(icao)
        if not airport:
            return None

        return {
            "airport": {
                "icao": airport.icao,
                "iata": airport.iata,
                "name": airport.name,
                "latitude": airport.latitude,
                "longitude": airport.longitude,
                "elevation_ft": airport.elevation_ft,
                "city": airport.city,
                "country": airport.country,
                "timezone": airport.timezone,
            },
            "runways": [
                {
                    "designation": rwy.designation,
                    "length_ft": rwy.length_ft,
                    "width_ft": rwy.width_ft,
                    "heading": rwy.heading,
                    "surface_type": rwy.surface_type,
                    "has_ils": rwy.has_ils,
                    "ils_identifier": rwy.ils_identifier,
                    "ils_frequency": rwy.ils_frequency,
                    "ils_category": rwy.ils_category,
                }
                for rwy in self.get_runways(icao)
            ],
            "taxiways": [
                {
                    "name": twy.name,
                    "type": twy.type,
                    "connects_from": twy.connects_from,
                    "connects_to": twy.connects_to,
                    "route_description": twy.route_description,
                }
                for twy in self.get_taxiways(icao)
            ],
            "frequencies": self.get_all_frequencies_dict(icao),
            "procedures": {
                "SID": [
                    {"name": proc.name, "runway": proc.runway, "description": proc.description}
                    for proc in self.get_procedures_by_type(icao, "SID")
                ],
                "STAR": [
                    {"name": proc.name, "runway": proc.runway, "description": proc.description}
                    for proc in self.get_procedures_by_type(icao, "STAR")
                ],
            },
        }
