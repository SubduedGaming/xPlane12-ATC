"""
Flight Monitor - Real-time Aircraft State Tracking

This module provides continuous monitoring of aircraft state at 10Hz using
X-Plane DataRefs. It runs in a separate thread to avoid blocking the main
X-Plane simulation loop while providing thread-safe access to current state.

Key Features:
- 10Hz update rate for responsive state tracking
- Thread-safe state access using locks
- Automatic DataRef resolution and caching
- Error handling with graceful degradation
- Comprehensive logging for debugging

Author: ATC AI System
Date: 2025-12-26
"""

from XPPython3 import xp
import threading
import time
from dataclasses import dataclass, field
from typing import Optional, Dict, Any
import logging

from datarefs import (
    DataRefs,
    DataRefTypes,
    DataRefRegistry,
    meters_to_feet,
    mps_to_knots,
    com_freq_to_mhz
)


# Configure logging
logger = logging.getLogger(__name__)


@dataclass
class FlightState:
    """
    Current state of the aircraft.

    This dataclass holds all relevant flight parameters updated by
    the FlightMonitor. All angles are in degrees, speeds in knots,
    altitudes in feet MSL unless otherwise noted.

    Thread Safety: Access via FlightMonitor.get_state() which uses locks.
    """

    # Position
    latitude: float = 0.0
    longitude: float = 0.0
    elevation_msl: float = 0.0
    heading_true: float = 0.0
    heading_magnetic: float = 0.0
    pitch: float = 0.0
    roll: float = 0.0

    # Speed
    ground_speed: float = 0.0           # knots
    indicated_airspeed: float = 0.0     # knots
    true_airspeed: float = 0.0          # knots
    vertical_speed: float = 0.0         # feet per minute

    # Altitude
    altitude_msl: float = 0.0           # feet MSL
    altitude_agl: float = 0.0           # feet AGL
    altitude_indicated: float = 0.0     # feet MSL (what pilot sees)

    # Aircraft state
    on_ground: bool = True
    parking_brake: bool = True
    gear_down: bool = True
    flaps_ratio: float = 0.0

    # Weather
    wind_speed: float = 0.0             # knots
    wind_direction: float = 0.0         # degrees true
    barometer: float = 29.92            # inches Hg
    visibility: float = 10000.0         # meters
    temperature: float = 15.0           # celsius

    # Radio
    com1_frequency: int = 0             # Hz
    com1_frequency_mhz: str = "0.000"   # MHz string
    transponder_code: int = 1200
    transponder_mode: int = 0

    # Navigation
    nav1_frequency: int = 0
    gps_destination_lat: float = 0.0
    gps_destination_lon: float = 0.0

    # Autopilot
    autopilot_engaged: bool = False
    autopilot_altitude: float = 0.0
    autopilot_heading: float = 0.0

    # Time
    zulu_time_seconds: float = 0.0
    local_time_seconds: float = 0.0

    # Metadata
    last_update: float = field(default_factory=time.time)

    def __str__(self):
        """Human-readable state summary for logging."""
        return (
            f"Position: {self.latitude:.4f}, {self.longitude:.4f} | "
            f"Alt: {self.altitude_msl:.0f}ft MSL ({self.altitude_agl:.0f}ft AGL) | "
            f"Hdg: {self.heading_true:.0f}° | "
            f"GS: {self.ground_speed:.0f}kt | "
            f"IAS: {self.indicated_airspeed:.0f}kt | "
            f"VS: {self.vertical_speed:+.0f}fpm | "
            f"OnGround: {self.on_ground}"
        )

    def to_dict(self):
        """Convert state to dictionary for serialization."""
        return {
            'position': {
                'latitude': self.latitude,
                'longitude': self.longitude,
                'altitude_msl': self.altitude_msl,
                'altitude_agl': self.altitude_agl,
                'heading': self.heading_true,
            },
            'speed': {
                'ground_speed': self.ground_speed,
                'indicated_airspeed': self.indicated_airspeed,
                'vertical_speed': self.vertical_speed,
            },
            'state': {
                'on_ground': self.on_ground,
                'parking_brake': self.parking_brake,
                'gear_down': self.gear_down,
            },
            'weather': {
                'wind_speed': self.wind_speed,
                'wind_direction': self.wind_direction,
                'barometer': self.barometer,
            },
            'radio': {
                'com1': self.com1_frequency_mhz,
                'transponder': self.transponder_code,
            }
        }


class FlightMonitor:
    """
    Monitors X-Plane flight data at 10Hz in a separate thread.

    This class manages continuous polling of X-Plane DataRefs to maintain
    an up-to-date picture of aircraft state. It handles DataRef resolution,
    caching, type conversion, and thread-safe state updates.

    Usage:
        monitor = FlightMonitor(config)
        monitor.start()

        # Later, from any thread:
        state = monitor.get_state()
        print(f"Current altitude: {state.altitude_msl} feet")

        monitor.stop()
    """

    def __init__(self, config):
        """
        Initialize the flight monitor.

        Args:
            config: Configuration object with update interval settings
        """
        self.config = config
        self.state = FlightState()
        self.state_lock = threading.Lock()  # Protects state during updates

        self.running = False
        self.update_thread: Optional[threading.Thread] = None

        # DataRef handles cache (populated on start)
        self.datarefs: Dict[str, Any] = {}

        # Performance metrics
        self.update_count = 0
        self.error_count = 0
        self.last_error_time = 0.0

        logger.info("FlightMonitor initialized")

    def start(self):
        """
        Start monitoring flight data.

        This will:
        1. Find and cache all DataRef handles
        2. Start the update thread at configured interval
        3. Begin continuous state updates
        """
        if self.running:
            logger.warning("FlightMonitor already running")
            return

        xp.log("FlightMonitor: Starting...")
        logger.info("Starting flight monitor")

        # Find all datarefs
        self._initialize_datarefs()

        # Start update thread
        self.running = True
        self.update_thread = threading.Thread(
            target=self._update_loop,
            name="FlightMonitor-UpdateLoop",
            daemon=True
        )
        self.update_thread.start()

        xp.log("FlightMonitor: Started successfully")
        logger.info("FlightMonitor started successfully")

    def stop(self):
        """
        Stop monitoring flight data.

        This will gracefully shut down the update thread and clean up resources.
        """
        if not self.running:
            return

        xp.log("FlightMonitor: Stopping...")
        logger.info("Stopping flight monitor")

        self.running = False

        if self.update_thread:
            self.update_thread.join(timeout=2.0)
            if self.update_thread.is_alive():
                logger.warning("Update thread did not stop cleanly")
            else:
                logger.info("Update thread stopped cleanly")

        xp.log(f"FlightMonitor: Stopped (Updates: {self.update_count}, Errors: {self.error_count})")
        logger.info(f"FlightMonitor stopped (Updates: {self.update_count}, Errors: {self.error_count})")

    def _initialize_datarefs(self):
        """
        Find and cache all DataRef handles.

        This must be called from the main X-Plane thread during initialization.
        DataRef handles are cached to avoid repeated lookups during updates.
        """
        dataref_list = [
            # Position
            ('latitude', DataRefs.LATITUDE),
            ('longitude', DataRefs.LONGITUDE),
            ('elevation_msl', DataRefs.ELEVATION),
            ('heading_true', DataRefs.HEADING),
            ('heading_magnetic', DataRefs.MAGNETIC_HEADING),
            ('pitch', DataRefs.PITCH),
            ('roll', DataRefs.ROLL),

            # Speed
            ('ground_speed', DataRefs.GROUND_SPEED),
            ('indicated_airspeed', DataRefs.INDICATED_AIRSPEED),
            ('true_airspeed', DataRefs.TRUE_AIRSPEED),
            ('vertical_speed', DataRefs.VERTICAL_SPEED),

            # Altitude
            ('altitude_msl', DataRefs.ALTITUDE_MSL),
            ('altitude_agl', DataRefs.ALTITUDE_AGL),
            ('altitude_indicated', DataRefs.ALTITUDE_PILOT),

            # Aircraft state
            ('on_ground', DataRefs.ON_GROUND),
            ('parking_brake', DataRefs.PARKING_BRAKE),
            ('gear_down', DataRefs.GEAR_DOWN),
            ('flaps_ratio', DataRefs.FLAPS_RATIO),

            # Weather
            ('wind_speed', DataRefs.WIND_SPEED),
            ('wind_direction', DataRefs.WIND_DIRECTION),
            ('barometer', DataRefs.BAROMETER),
            ('visibility', DataRefs.VISIBILITY),
            ('temperature', DataRefs.TEMPERATURE),

            # Radio
            ('com1_frequency', DataRefs.COM1_FREQ),
            ('transponder_code', DataRefs.TRANSPONDER_CODE),
            ('transponder_mode', DataRefs.TRANSPONDER_MODE),

            # Navigation
            ('nav1_frequency', DataRefs.NAV1_FREQ),
            ('gps_dest_lat', DataRefs.GPS_DEST_LAT),
            ('gps_dest_lon', DataRefs.GPS_DEST_LON),

            # Autopilot
            ('autopilot_state', DataRefs.AUTOPILOT_STATE),
            ('autopilot_altitude', DataRefs.AUTOPILOT_ALTITUDE),
            ('autopilot_heading', DataRefs.AUTOPILOT_HEADING),

            # Time
            ('zulu_time', DataRefs.ZULU_TIME_SEC),
            ('local_time', DataRefs.LOCAL_TIME_SEC),
        ]

        found_count = 0
        missing_count = 0

        for name, dataref_path in dataref_list:
            try:
                dataref = xp.findDataRef(dataref_path)
                if dataref:
                    self.datarefs[name] = {
                        'handle': dataref,
                        'path': dataref_path,
                        'type': DataRefRegistry.get_type(dataref_path)
                    }
                    found_count += 1
                    logger.debug(f"Found dataref '{name}' -> {dataref_path}")
                else:
                    missing_count += 1
                    logger.warning(f"Could not find dataref '{name}' at {dataref_path}")
                    xp.log(f"FlightMonitor: WARNING - Missing dataref '{name}' at {dataref_path}")
            except Exception as e:
                missing_count += 1
                logger.error(f"Error finding dataref '{name}': {e}")

        xp.log(f"FlightMonitor: Initialized {found_count} datarefs ({missing_count} missing)")
        logger.info(f"Initialized {found_count} datarefs ({missing_count} missing)")

    def _update_loop(self):
        """
        Main update loop - runs at configured interval.

        This loop continuously reads DataRefs and updates the flight state.
        It includes error handling to prevent a single bad DataRef from
        crashing the entire monitoring system.
        """
        interval = self.config.get('xplane.update_interval', 0.1)
        logger.info(f"Update loop starting with {interval}s interval ({1/interval:.1f}Hz)")

        while self.running:
            try:
                loop_start = time.time()

                # Update state
                self._update_state()
                self.update_count += 1

                # Log periodically
                if self.update_count % 100 == 0:
                    logger.debug(f"Update #{self.update_count}: {self.state}")

                # Maintain update rate
                elapsed = time.time() - loop_start
                sleep_time = max(0, interval - elapsed)

                if sleep_time == 0 and self.update_count % 100 == 0:
                    logger.warning(f"Update loop running slow: {elapsed:.3f}s (target: {interval}s)")

                time.sleep(sleep_time)

            except Exception as e:
                self.error_count += 1
                current_time = time.time()

                # Throttle error logging (max once per second)
                if current_time - self.last_error_time > 1.0:
                    xp.log(f"FlightMonitor: Error in update loop - {e}")
                    logger.error(f"Error in update loop: {e}", exc_info=True)
                    self.last_error_time = current_time

                time.sleep(1.0)  # Longer sleep on error to avoid spam

        logger.info("Update loop exited")

    def _update_state(self):
        """
        Read all datarefs and update state.

        This method reads all cached DataRefs and updates the FlightState
        object. It uses a lock to ensure thread-safe updates.
        """
        with self.state_lock:
            # Position
            self._read_dataref('latitude', 'latitude')
            self._read_dataref('longitude', 'longitude')

            # Elevation needs conversion from meters to feet
            if 'elevation_msl' in self.datarefs:
                elevation_m = self._read_dataref_raw('elevation_msl')
                self.state.elevation_msl = meters_to_feet(elevation_m)

            self._read_dataref('heading_true', 'heading_true')
            self._read_dataref('heading_magnetic', 'heading_magnetic')
            self._read_dataref('pitch', 'pitch')
            self._read_dataref('roll', 'roll')

            # Speed (convert m/s to knots where needed)
            if 'ground_speed' in self.datarefs:
                gs_mps = self._read_dataref_raw('ground_speed')
                self.state.ground_speed = mps_to_knots(gs_mps)

            self._read_dataref('indicated_airspeed', 'indicated_airspeed')

            if 'true_airspeed' in self.datarefs:
                tas_mps = self._read_dataref_raw('true_airspeed')
                self.state.true_airspeed = mps_to_knots(tas_mps)

            self._read_dataref('vertical_speed', 'vertical_speed')

            # Altitude (convert meters to feet)
            if 'altitude_msl' in self.datarefs:
                alt_m = self._read_dataref_raw('altitude_msl')
                self.state.altitude_msl = meters_to_feet(alt_m)

            if 'altitude_agl' in self.datarefs:
                agl_m = self._read_dataref_raw('altitude_agl')
                self.state.altitude_agl = meters_to_feet(agl_m)

            self._read_dataref('altitude_indicated', 'altitude_indicated')

            # Aircraft state
            if 'on_ground' in self.datarefs:
                self.state.on_ground = bool(self._read_dataref_raw('on_ground'))

            if 'parking_brake' in self.datarefs:
                pb = self._read_dataref_raw('parking_brake')
                self.state.parking_brake = bool(pb > 0.5)

            if 'gear_down' in self.datarefs:
                self.state.gear_down = bool(self._read_dataref_raw('gear_down'))

            self._read_dataref('flaps_ratio', 'flaps_ratio')

            # Weather
            self._read_dataref('wind_speed', 'wind_speed')
            self._read_dataref('wind_direction', 'wind_direction')
            self._read_dataref('barometer', 'barometer')
            self._read_dataref('visibility', 'visibility')
            self._read_dataref('temperature', 'temperature')

            # Radio
            if 'com1_frequency' in self.datarefs:
                freq_hz = self._read_dataref_raw('com1_frequency')
                self.state.com1_frequency = freq_hz
                self.state.com1_frequency_mhz = com_freq_to_mhz(freq_hz)

            self._read_dataref('transponder_code', 'transponder_code')
            self._read_dataref('transponder_mode', 'transponder_mode')

            # Navigation
            self._read_dataref('nav1_frequency', 'nav1_frequency')
            self._read_dataref('gps_dest_lat', 'gps_destination_lat')
            self._read_dataref('gps_dest_lon', 'gps_destination_lon')

            # Autopilot
            if 'autopilot_state' in self.datarefs:
                self.state.autopilot_engaged = bool(self._read_dataref_raw('autopilot_state'))

            self._read_dataref('autopilot_altitude', 'autopilot_altitude')
            self._read_dataref('autopilot_heading', 'autopilot_heading')

            # Time
            self._read_dataref('zulu_time', 'zulu_time_seconds')
            self._read_dataref('local_time', 'local_time_seconds')

            # Update timestamp
            self.state.last_update = time.time()

    def _read_dataref_raw(self, name):
        """
        Read a DataRef value without assignment to state.

        Args:
            name: DataRef name (from datarefs dict)

        Returns:
            Raw value from X-Plane
        """
        if name not in self.datarefs:
            return None

        dataref_info = self.datarefs[name]
        handle = dataref_info['handle']
        dataref_type = dataref_info['type']

        try:
            if dataref_type == DataRefTypes.INT:
                return xp.getDatai(handle)
            elif dataref_type == DataRefTypes.FLOAT:
                return xp.getDataf(handle)
            elif dataref_type == DataRefTypes.DOUBLE:
                return xp.getDatad(handle)
            else:
                return xp.getDataf(handle)  # Default to float
        except Exception as e:
            logger.debug(f"Error reading dataref '{name}': {e}")
            return None

    def _read_dataref(self, dataref_name, state_attr):
        """
        Read a DataRef and assign directly to state attribute.

        Args:
            dataref_name: DataRef name (from datarefs dict)
            state_attr: FlightState attribute name
        """
        value = self._read_dataref_raw(dataref_name)
        if value is not None:
            setattr(self.state, state_attr, value)

    def get_state(self) -> FlightState:
        """
        Get current flight state (thread-safe).

        Returns:
            Current FlightState object (copy)
        """
        with self.state_lock:
            # Return a copy to prevent external modification
            return FlightState(**self.state.__dict__)

    def get_state_snapshot(self) -> Dict[str, Any]:
        """
        Get current state as a dictionary snapshot.

        Returns:
            Dictionary representation of current state
        """
        state = self.get_state()
        return state.to_dict()

    # Convenience methods for common queries

    def is_airborne(self) -> bool:
        """
        Check if aircraft is airborne.

        Returns:
            True if not on ground and more than 50 feet AGL
        """
        state = self.get_state()
        return not state.on_ground and state.altitude_agl > 50

    def is_on_ground(self) -> bool:
        """
        Check if aircraft is on ground.

        Returns:
            True if on ground
        """
        state = self.get_state()
        return state.on_ground

    def is_parked(self) -> bool:
        """
        Check if aircraft is parked (on ground with parking brake).

        Returns:
            True if parked
        """
        state = self.get_state()
        return state.on_ground and state.parking_brake and state.ground_speed < 1.0

    def is_taxiing(self) -> bool:
        """
        Check if aircraft is taxiing.

        Returns:
            True if on ground, moving, no parking brake
        """
        state = self.get_state()
        return (state.on_ground and
                not state.parking_brake and
                state.ground_speed > 1.0)

    def get_position(self):
        """
        Get current position.

        Returns:
            Tuple of (latitude, longitude, altitude_msl)
        """
        state = self.get_state()
        return (state.latitude, state.longitude, state.altitude_msl)

    def get_nearest_airport(self) -> str:
        """
        Find nearest airport (placeholder for now).

        TODO: Implement airport database lookup based on lat/lon

        Returns:
            Airport ICAO code
        """
        # TODO: Implement actual airport lookup
        # For MVP, return hardcoded airport
        return "KJFK"

    def get_performance_stats(self) -> Dict[str, Any]:
        """
        Get performance statistics.

        Returns:
            Dictionary with update count, error count, etc.
        """
        return {
            'running': self.running,
            'update_count': self.update_count,
            'error_count': self.error_count,
            'datarefs_loaded': len(self.datarefs),
            'update_rate_hz': 1.0 / self.config.get('xplane.update_interval', 0.1)
        }
