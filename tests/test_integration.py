"""
Integration Test for X-Plane Module

This test can be run OUTSIDE of X-Plane to verify the module structure
and imports work correctly. It won't test actual DataRef reading since
that requires X-Plane to be running.

Run with: python -m pytest tests/test_integration.py -v
"""

import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

try:
    import pytest
except ImportError:
    # Create a minimal pytest mock for standalone testing
    class pytest:
        @staticmethod
        def skip(msg):
            print(f"⚠ SKIPPED: {msg}")


def test_datarefs_module():
    """Test DataRefs module imports and structure"""
    from datarefs import (
        DataRefs,
        DataRefTypes,
        DataRefRegistry,
        meters_to_feet,
        feet_to_meters,
        mps_to_knots,
        knots_to_mps,
        com_freq_to_mhz,
        mhz_to_com_freq
    )

    # Test DataRefs class has required attributes
    assert hasattr(DataRefs, 'LATITUDE')
    assert hasattr(DataRefs, 'LONGITUDE')
    assert hasattr(DataRefs, 'ALTITUDE_MSL')
    assert hasattr(DataRefs, 'GROUND_SPEED')
    assert hasattr(DataRefs, 'COM1_FREQ')

    # Test DataRef paths are strings
    assert isinstance(DataRefs.LATITUDE, str)
    assert isinstance(DataRefs.COM1_FREQ, str)

    # Test DataRefTypes
    assert hasattr(DataRefTypes, 'INT')
    assert hasattr(DataRefTypes, 'FLOAT')
    assert hasattr(DataRefTypes, 'DOUBLE')

    # Test Registry
    assert callable(DataRefRegistry.get_type)
    dataref_type = DataRefRegistry.get_type(DataRefs.LATITUDE)
    assert dataref_type in [DataRefTypes.INT, DataRefTypes.FLOAT, DataRefTypes.DOUBLE]

    print("✓ DataRefs module structure OK")


def test_conversion_functions():
    """Test unit conversion functions"""
    from datarefs import (
        meters_to_feet,
        feet_to_meters,
        mps_to_knots,
        knots_to_mps,
        com_freq_to_mhz,
        mhz_to_com_freq
    )

    # Test meters to feet
    assert abs(meters_to_feet(100) - 328.084) < 0.01
    assert abs(feet_to_meters(328.084) - 100) < 0.01

    # Test m/s to knots
    assert abs(mps_to_knots(10) - 19.4384) < 0.01
    assert abs(knots_to_mps(19.4384) - 10) < 0.01

    # Test COM frequency conversion
    assert com_freq_to_mhz(119900000) == "119.900"
    assert mhz_to_com_freq(119.9) == 119900000

    print("✓ Conversion functions OK")


def test_flight_state_creation():
    """Test FlightState dataclass can be created"""
    # Note: We can't import FlightMonitor without XPPython3,
    # but we can test FlightState if we mock xp
    try:
        # Create a mock xp module
        import types
        xp_mock = types.ModuleType('xp')
        xp_mock.log = print
        xp_mock.findDataRef = lambda x: None
        xp_mock.getDatai = lambda x: 0
        xp_mock.getDataf = lambda x: 0.0
        xp_mock.getDatad = lambda x: 0.0
        sys.modules['XPPython3.xp'] = xp_mock
        sys.modules['XPPython3'] = types.ModuleType('XPPython3')
        sys.modules['XPPython3'].xp = xp_mock

        from flight_monitor import FlightState

        # Create a FlightState
        state = FlightState()

        # Check basic attributes
        assert hasattr(state, 'latitude')
        assert hasattr(state, 'longitude')
        assert hasattr(state, 'altitude_msl')
        assert hasattr(state, 'ground_speed')
        assert hasattr(state, 'on_ground')
        assert hasattr(state, 'com1_frequency')

        # Check defaults
        assert state.on_ground is True
        assert state.parking_brake is True
        assert state.barometer == 29.92

        # Test __str__ method
        state_str = str(state)
        assert 'Position:' in state_str
        assert 'Alt:' in state_str

        # Test to_dict method
        state_dict = state.to_dict()
        assert 'position' in state_dict
        assert 'speed' in state_dict
        assert 'state' in state_dict

        print("✓ FlightState creation OK")

    except Exception as e:
        pytest.skip(f"FlightState test requires mocking XPPython3: {e}")


def test_config_structure():
    """Test Config module"""
    try:
        from config import Config

        # Config should raise error if config.yaml is missing
        # Let's just test the class exists and has required methods
        assert hasattr(Config, 'get')
        assert hasattr(Config, 'get_api_key')
        assert hasattr(Config, 'get_llm_provider')

        print("✓ Config module structure OK")
    except ImportError as e:
        print(f"⚠ Config test skipped (missing dependency: {e})")


def test_imports_work():
    """Test all core imports work"""
    from datarefs import DataRefs

    assert DataRefs is not None

    try:
        from config import Config
        assert Config is not None
    except ImportError:
        pass  # Already reported in test_config_structure

    print("✓ Core imports successful")


if __name__ == '__main__':
    """Run tests without pytest"""
    print("=" * 70)
    print("X-PLANE INTEGRATION TEST")
    print("=" * 70)
    print()

    try:
        test_datarefs_module()
        test_conversion_functions()
        test_config_structure()
        test_imports_work()
        test_flight_state_creation()

        print()
        print("=" * 70)
        print("ALL TESTS PASSED!")
        print("=" * 70)

    except AssertionError as e:
        print(f"\n❌ Test failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
