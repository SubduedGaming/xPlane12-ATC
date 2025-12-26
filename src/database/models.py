"""
SQLAlchemy database models for airport information.

This module defines the database schema for storing airport data including:
- Airport information (ICAO, coordinates, elevation)
- Runway configurations (designations, headings, dimensions, ILS)
- Taxiway routes and connections
- Radio frequencies (tower, ground, ATIS, approach, etc.)
"""

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker

Base = declarative_base()


class Airport(Base):
    """Airport information table.

    Stores core airport data including identification, location, and metadata.
    """

    __tablename__ = "airports"

    # Primary identification
    id = Column(Integer, primary_key=True, autoincrement=True)
    icao = Column(String(4), unique=True, nullable=False, index=True)
    iata = Column(String(3), unique=True, nullable=True)
    name = Column(String(255), nullable=False)

    # Geographic location
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    elevation_ft = Column(Integer, nullable=False)

    # Additional information
    city = Column(String(100), nullable=True)
    country = Column(String(100), nullable=True)
    timezone = Column(String(50), nullable=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    runways = relationship("Runway", back_populates="airport", cascade="all, delete-orphan")
    taxiways = relationship("Taxiway", back_populates="airport", cascade="all, delete-orphan")
    frequencies = relationship("Frequency", back_populates="airport", cascade="all, delete-orphan")
    procedures = relationship("Procedure", back_populates="airport", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Airport(icao='{self.icao}', name='{self.name}')>"


class Runway(Base):
    """Runway information table.

    Stores runway configurations including designations, dimensions, headings,
    and ILS information for precision approaches.
    """

    __tablename__ = "runways"

    # Primary key and foreign key
    id = Column(Integer, primary_key=True, autoincrement=True)
    airport_id = Column(Integer, ForeignKey("airports.id"), nullable=False, index=True)

    # Runway identification
    designation = Column(String(3), nullable=False)  # e.g., "09L", "27R"

    # Physical dimensions
    length_ft = Column(Integer, nullable=False)
    width_ft = Column(Integer, nullable=True)

    # Heading and position
    heading = Column(Integer, nullable=False)  # Magnetic heading in degrees
    latitude = Column(Float, nullable=True)  # Threshold latitude
    longitude = Column(Float, nullable=True)  # Threshold longitude
    elevation_ft = Column(Integer, nullable=True)  # Threshold elevation

    # Surface information
    surface_type = Column(String(50), nullable=True)  # e.g., "ASPHALT", "CONCRETE"

    # ILS information
    has_ils = Column(Boolean, default=False)
    ils_identifier = Column(String(4), nullable=True)  # e.g., "I-RR", "I-AA"
    ils_frequency = Column(Float, nullable=True)  # e.g., 110.30
    ils_category = Column(String(10), nullable=True)  # e.g., "CAT-II", "CAT-III"

    # Operational capabilities
    precision_approach = Column(Boolean, default=False)

    # Notes
    notes = Column(Text, nullable=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    airport = relationship("Airport", back_populates="runways")

    def __repr__(self):
        return f"<Runway(airport='{self.airport.icao if self.airport else 'N/A'}', designation='{self.designation}')>"


class Taxiway(Base):
    """Taxiway information table.

    Stores taxiway routes, connections, and common paths used for
    ground movement between runways and terminals.
    """

    __tablename__ = "taxiways"

    # Primary key and foreign key
    id = Column(Integer, primary_key=True, autoincrement=True)
    airport_id = Column(Integer, ForeignKey("airports.id"), nullable=False, index=True)

    # Taxiway identification
    name = Column(String(10), nullable=False)  # e.g., "A", "B", "C1"

    # Type of taxiway
    type = Column(String(50), nullable=True)  # e.g., "MAIN", "RAPID_EXIT", "APRON"

    # Connected runways/areas
    connects_from = Column(String(100), nullable=True)  # e.g., "27R", "Terminal 5"
    connects_to = Column(String(100), nullable=True)

    # Route description
    route_description = Column(Text, nullable=True)

    # Lighting and guidance
    has_centerline_lights = Column(Boolean, default=False)
    has_edge_lights = Column(Boolean, default=False)
    has_stop_bars = Column(Boolean, default=False)

    # Width
    width_ft = Column(Integer, nullable=True)

    # Notes
    notes = Column(Text, nullable=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    airport = relationship("Airport", back_populates="taxiways")

    def __repr__(self):
        return f"<Taxiway(airport='{self.airport.icao if self.airport else 'N/A'}', name='{self.name}')>"


class Frequency(Base):
    """Radio frequency information table.

    Stores all radio frequencies used at the airport including
    tower, ground, ATIS, approach, departure, and clearance delivery.
    """

    __tablename__ = "frequencies"

    # Primary key and foreign key
    id = Column(Integer, primary_key=True, autoincrement=True)
    airport_id = Column(Integer, ForeignKey("airports.id"), nullable=False, index=True)

    # Frequency type
    type = Column(String(50), nullable=False, index=True)  # e.g., "TOWER", "GROUND", "ATIS"

    # Frequency value
    frequency = Column(Float, nullable=False)  # e.g., 118.50, 121.90

    # Callsign
    callsign = Column(String(100), nullable=True)  # e.g., "Heathrow Tower", "Heathrow Ground"

    # Additional designation (for multiple frequencies of same type)
    designation = Column(String(50), nullable=True)  # e.g., "GMC 1", "GMC 2", "Arrival", "Departure"

    # Coverage area (for approach/departure frequencies)
    coverage_area = Column(String(100), nullable=True)

    # Notes
    notes = Column(Text, nullable=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    airport = relationship("Airport", back_populates="frequencies")

    def __repr__(self):
        return f"<Frequency(airport='{self.airport.icao if self.airport else 'N/A'}', type='{self.type}', freq={self.frequency})>"


class Procedure(Base):
    """Standard procedures table.

    Stores Standard Instrument Departures (SIDs), Standard Terminal Arrival Routes (STARs),
    and other standard procedures.
    """

    __tablename__ = "procedures"

    # Primary key and foreign key
    id = Column(Integer, primary_key=True, autoincrement=True)
    airport_id = Column(Integer, ForeignKey("airports.id"), nullable=False, index=True)

    # Procedure identification
    type = Column(String(20), nullable=False)  # e.g., "SID", "STAR", "APPROACH"
    name = Column(String(50), nullable=False)  # e.g., "BOGNA1G", "CPT4E"

    # Associated runway(s)
    runway = Column(String(10), nullable=True)  # e.g., "09L", "27R", "ALL"

    # Procedure description
    description = Column(Text, nullable=True)

    # Initial/final waypoints
    initial_waypoint = Column(String(10), nullable=True)
    final_waypoint = Column(String(10), nullable=True)

    # Transition(s)
    transitions = Column(Text, nullable=True)  # JSON or comma-separated

    # Notes
    notes = Column(Text, nullable=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    airport = relationship("Airport", back_populates="procedures")

    def __repr__(self):
        return f"<Procedure(airport='{self.airport.icao if self.airport else 'N/A'}', type='{self.type}', name='{self.name}')>"


# Database utility functions
def create_database(db_path: str = "airports.db", echo: bool = False):
    """Create database and all tables.

    Args:
        db_path: Path to the SQLite database file
        echo: Whether to echo SQL statements (for debugging)

    Returns:
        SQLAlchemy engine instance
    """
    engine = create_engine(f"sqlite:///{db_path}", echo=echo)
    Base.metadata.create_all(engine)
    return engine


def get_session(engine):
    """Create a new database session.

    Args:
        engine: SQLAlchemy engine instance

    Returns:
        SQLAlchemy session instance
    """
    Session = sessionmaker(bind=engine)
    return Session()
