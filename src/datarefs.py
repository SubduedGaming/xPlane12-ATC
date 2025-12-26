"""
X-Plane DataRef Definitions

DataRefs are the primary interface for reading data from X-Plane.
This module defines all the DataRef paths used by the ATC AI system
to monitor aircraft state, weather, and radio frequencies.

Author: ATC AI System
Date: 2025-12-26
"""


class DataRefs:
    """
    X-Plane DataRef path definitions for ATC operations.

    DataRefs are organized by category for easy reference:
    - Position: Aircraft location and orientation
    - Speed: Ground speed, airspeed (indicated and true)
    - Altitude: MSL and AGL measurements
    - Aircraft State: On-ground status, gear, brakes
    - Weather: Wind, pressure, visibility, temperature
    - Radio: COM frequencies, transponder
    - Navigation: GPS, NAV frequencies

    All paths are validated against X-Plane 12 documentation.
    """

    # =========================================================================
    # POSITION DATA
    # =========================================================================

    # Geographic coordinates
    LATITUDE = "sim/flightmodel/position/latitude"              # degrees
    LONGITUDE = "sim/flightmodel/position/longitude"            # degrees
    ELEVATION = "sim/flightmodel/position/elevation"            # meters MSL

    # Orientation
    HEADING = "sim/flightmodel/position/true_psi"              # degrees true
    PITCH = "sim/flightmodel/position/true_theta"              # degrees
    ROLL = "sim/flightmodel/position/true_phi"                 # degrees
    MAGNETIC_HEADING = "sim/flightmodel/position/mag_psi"      # degrees magnetic

    # =========================================================================
    # SPEED DATA
    # =========================================================================

    GROUND_SPEED = "sim/flightmodel/position/groundspeed"      # m/s
    INDICATED_AIRSPEED = "sim/flightmodel/position/indicated_airspeed"  # knots IAS
    TRUE_AIRSPEED = "sim/flightmodel/position/true_airspeed"   # m/s
    VERTICAL_SPEED = "sim/flightmodel/position/vh_ind"         # ft/min

    # =========================================================================
    # ALTITUDE DATA
    # =========================================================================

    ALTITUDE_MSL = "sim/flightmodel/position/elevation"        # meters MSL
    ALTITUDE_AGL = "sim/flightmodel/position/y_agl"           # meters AGL
    ALTITUDE_PILOT = "sim/flightmodel/misc/h_ind"             # feet MSL (pilot display)

    # =========================================================================
    # AIRCRAFT STATE
    # =========================================================================

    ON_GROUND = "sim/flightmodel/failures/onground_any"        # boolean (0 or 1)
    PARKING_BRAKE = "sim/flightmodel/controls/parkbrake"       # 0.0 to 1.0
    GEAR_DOWN = "sim/flightmodel/controls/gear_handle_down"    # boolean
    FLAPS_RATIO = "sim/flightmodel/controls/flaprqst"         # 0.0 to 1.0
    ENGINE_RUNNING = "sim/flightmodel/engine/ENGN_running"     # array of booleans

    # =========================================================================
    # WEATHER DATA
    # =========================================================================

    WIND_SPEED = "sim/weather/wind_speed_kt[0]"               # knots (at aircraft altitude)
    WIND_DIRECTION = "sim/weather/wind_direction_degt[0]"     # degrees true
    BAROMETER = "sim/weather/barometer_sealevel_inhg"         # inches Hg
    VISIBILITY = "sim/weather/visibility_reported_m"           # meters
    TEMPERATURE = "sim/weather/temperature_ambient_c"          # celsius

    # Cloud layers
    CLOUD_BASE_MSL_0 = "sim/weather/cloud_base_msl_m[0]"     # meters MSL
    CLOUD_TOPS_MSL_0 = "sim/weather/cloud_tops_msl_m[0]"     # meters MSL
    CLOUD_COVERAGE_0 = "sim/weather/cloud_coverage[0]"        # 0-4 (clear to overcast)

    # =========================================================================
    # RADIO & COMMUNICATIONS
    # =========================================================================

    # COM radios (frequencies in Hz, e.g., 119900000 = 119.900 MHz)
    COM1_FREQ = "sim/cockpit2/radios/actuators/com1_frequency_hz"
    COM1_STANDBY = "sim/cockpit2/radios/actuators/com1_standby_frequency_hz"
    COM2_FREQ = "sim/cockpit2/radios/actuators/com2_frequency_hz"
    COM2_STANDBY = "sim/cockpit2/radios/actuators/com2_standby_frequency_hz"

    # Transponder (squawk code, e.g., 1200, 7700)
    TRANSPONDER_CODE = "sim/cockpit2/radios/actuators/transponder_code"
    TRANSPONDER_MODE = "sim/cockpit2/radios/actuators/transponder_mode"  # 0=OFF, 1=STBY, 2=ON, 3=ALT

    # =========================================================================
    # NAVIGATION
    # =========================================================================

    # NAV radios (frequencies in Hz)
    NAV1_FREQ = "sim/cockpit2/radios/actuators/nav1_frequency_hz"
    NAV1_STANDBY = "sim/cockpit2/radios/actuators/nav1_standby_frequency_hz"
    NAV2_FREQ = "sim/cockpit2/radios/actuators/nav2_frequency_hz"

    # GPS/FMS
    GPS_DEST_LAT = "sim/flightmodel/misc/h_ind_lat2_deg"      # destination latitude
    GPS_DEST_LON = "sim/flightmodel/misc/h_ind_lon2_deg"      # destination longitude
    GPS_COURSE = "sim/cockpit2/radios/indicators/gps_dme_distance_nm"

    # Autopilot
    AUTOPILOT_STATE = "sim/cockpit/autopilot/autopilot_state"  # boolean
    AUTOPILOT_ALTITUDE = "sim/cockpit/autopilot/altitude"      # feet
    AUTOPILOT_HEADING = "sim/cockpit/autopilot/heading"        # degrees
    AUTOPILOT_AIRSPEED = "sim/cockpit/autopilot/airspeed"     # knots

    # =========================================================================
    # AIRCRAFT IDENTIFICATION
    # =========================================================================

    AIRCRAFT_TAILNUMBER = "sim/aircraft/view/acf_tailnum"     # string
    AIRCRAFT_ICAO = "sim/aircraft/view/acf_ICAO"              # string

    # =========================================================================
    # TIME & DATE
    # =========================================================================

    ZULU_TIME_SEC = "sim/time/zulu_time_sec"                  # seconds since midnight
    LOCAL_TIME_SEC = "sim/time/local_time_sec"                # seconds since midnight
    DATE_DAYS = "sim/time/local_date_days"                    # days since Jan 1st


class DataRefTypes:
    """
    DataRef data types for proper reading.

    X-Plane DataRefs can be:
    - INT: Integer values (use xp.getDatai)
    - FLOAT: Single float (use xp.getDataf)
    - DOUBLE: Double precision (use xp.getDatad)
    - FLOAT_ARRAY: Array of floats (use xp.getDatavf)
    - INT_ARRAY: Array of ints (use xp.getDatavi)
    - BYTE_ARRAY: String data (use xp.getDatab)
    """

    INT = 'int'
    FLOAT = 'float'
    DOUBLE = 'double'
    FLOAT_ARRAY = 'float_array'
    INT_ARRAY = 'int_array'
    BYTE_ARRAY = 'byte_array'


class DataRefRegistry:
    """
    Registry of DataRefs with their types for automatic reading.

    This helps the FlightMonitor automatically determine how to read
    each DataRef without manual type specification.
    """

    REGISTRY = {
        # Position (doubles for precision)
        DataRefs.LATITUDE: DataRefTypes.DOUBLE,
        DataRefs.LONGITUDE: DataRefTypes.DOUBLE,
        DataRefs.ELEVATION: DataRefTypes.DOUBLE,

        # Orientation (floats)
        DataRefs.HEADING: DataRefTypes.FLOAT,
        DataRefs.PITCH: DataRefTypes.FLOAT,
        DataRefs.ROLL: DataRefTypes.FLOAT,
        DataRefs.MAGNETIC_HEADING: DataRefTypes.FLOAT,

        # Speed (floats)
        DataRefs.GROUND_SPEED: DataRefTypes.FLOAT,
        DataRefs.INDICATED_AIRSPEED: DataRefTypes.FLOAT,
        DataRefs.TRUE_AIRSPEED: DataRefTypes.FLOAT,
        DataRefs.VERTICAL_SPEED: DataRefTypes.FLOAT,

        # Altitude
        DataRefs.ALTITUDE_MSL: DataRefTypes.DOUBLE,
        DataRefs.ALTITUDE_AGL: DataRefTypes.DOUBLE,
        DataRefs.ALTITUDE_PILOT: DataRefTypes.FLOAT,

        # Aircraft state
        DataRefs.ON_GROUND: DataRefTypes.INT,
        DataRefs.PARKING_BRAKE: DataRefTypes.FLOAT,
        DataRefs.GEAR_DOWN: DataRefTypes.INT,
        DataRefs.FLAPS_RATIO: DataRefTypes.FLOAT,

        # Weather
        DataRefs.WIND_SPEED: DataRefTypes.FLOAT,
        DataRefs.WIND_DIRECTION: DataRefTypes.FLOAT,
        DataRefs.BAROMETER: DataRefTypes.FLOAT,
        DataRefs.VISIBILITY: DataRefTypes.FLOAT,
        DataRefs.TEMPERATURE: DataRefTypes.FLOAT,

        # Radio
        DataRefs.COM1_FREQ: DataRefTypes.INT,
        DataRefs.COM1_STANDBY: DataRefTypes.INT,
        DataRefs.COM2_FREQ: DataRefTypes.INT,
        DataRefs.TRANSPONDER_CODE: DataRefTypes.INT,
        DataRefs.TRANSPONDER_MODE: DataRefTypes.INT,

        # Navigation
        DataRefs.NAV1_FREQ: DataRefTypes.INT,
        DataRefs.NAV2_FREQ: DataRefTypes.INT,
        DataRefs.GPS_DEST_LAT: DataRefTypes.DOUBLE,
        DataRefs.GPS_DEST_LON: DataRefTypes.DOUBLE,

        # Autopilot
        DataRefs.AUTOPILOT_STATE: DataRefTypes.INT,
        DataRefs.AUTOPILOT_ALTITUDE: DataRefTypes.FLOAT,
        DataRefs.AUTOPILOT_HEADING: DataRefTypes.FLOAT,

        # Time
        DataRefs.ZULU_TIME_SEC: DataRefTypes.FLOAT,
        DataRefs.LOCAL_TIME_SEC: DataRefTypes.FLOAT,
    }

    @classmethod
    def get_type(cls, dataref_path):
        """
        Get the data type for a DataRef path.

        Args:
            dataref_path: The DataRef path string

        Returns:
            DataRefTypes value, or FLOAT as default
        """
        return cls.REGISTRY.get(dataref_path, DataRefTypes.FLOAT)


# Convenience functions for unit conversion
def meters_to_feet(meters):
    """Convert meters to feet."""
    return meters * 3.28084


def feet_to_meters(feet):
    """Convert feet to meters."""
    return feet / 3.28084


def mps_to_knots(mps):
    """Convert meters per second to knots."""
    return mps * 1.94384


def knots_to_mps(knots):
    """Convert knots to meters per second."""
    return knots / 1.94384


def com_freq_to_mhz(freq_hz):
    """
    Convert COM frequency from Hz to MHz string.

    Args:
        freq_hz: Frequency in Hz (e.g., 119900000)

    Returns:
        Formatted string (e.g., "119.900")
    """
    freq_mhz = freq_hz / 1000000.0
    return f"{freq_mhz:.3f}"


def mhz_to_com_freq(freq_mhz):
    """
    Convert COM frequency from MHz to Hz.

    Args:
        freq_mhz: Frequency in MHz (e.g., 119.9)

    Returns:
        Frequency in Hz (e.g., 119900000)
    """
    return int(freq_mhz * 1000000)
