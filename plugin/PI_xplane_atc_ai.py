"""
XPPython3 Plugin Entry Point - ATC AI System

This file MUST be placed in: X-Plane 12/Resources/plugins/PythonPlugins/

The PI_ prefix is required by XPPython3 for plugin discovery.
This plugin integrates the ATC AI system with X-Plane, providing:
- Real-time flight monitoring
- Voice communication interface
- AI-powered ATC responses
- Menu integration

Author: ATC AI System
Date: 2025-12-26
"""

from XPPython3 import xp
import sys
import os
import logging
from pathlib import Path

# ============================================================================
# PATH SETUP
# ============================================================================

# Get plugin directory
plugin_path = Path(__file__).parent.absolute()

# Calculate src directory path
# Assumes structure: project_root/plugin/PI_xplane_atc_ai.py
#                    project_root/src/...
project_root = plugin_path.parent
src_path = project_root / 'src'

# Add src to Python path
sys.path.insert(0, str(src_path))

# Setup logging
log_dir = project_root / 'logs'
log_dir.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_dir / 'xplane_atc_ai.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

# ============================================================================
# IMPORTS
# ============================================================================

try:
    from flight_monitor import FlightMonitor
    from config import Config
    logger.info("Successfully imported core modules")
except ImportError as e:
    logger.error(f"Failed to import core modules: {e}")
    logger.error(f"Python path: {sys.path}")
    logger.error(f"src_path: {src_path}")
    raise


# ============================================================================
# PLUGIN CLASS
# ============================================================================

class PythonInterface:
    """
    XPPython3 Plugin Interface for ATC AI System.

    This class implements the required XPPython3 plugin interface and manages
    the lifecycle of the ATC AI system within X-Plane.

    Plugin Lifecycle:
    1. XPluginStart() - Called when X-Plane loads the plugin
    2. XPluginEnable() - Called when plugin is enabled (can be disabled/re-enabled)
    3. XPluginDisable() - Called when plugin is disabled
    4. XPluginStop() - Called when X-Plane unloads the plugin

    The plugin creates a menu in X-Plane for controlling the system.
    """

    def __init__(self):
        """Initialize plugin metadata and state."""
        # Plugin metadata (displayed in X-Plane's plugin manager)
        self.Name = "XPlane ATC AI"
        self.Sig = "xplane.atc.ai.v1"
        self.Desc = "AI-Powered ATC Communication System"
        self.Info = self.Name + " " + "v0.1.0-MVP"

        # Core components
        self.config = None
        self.flight_monitor = None

        # Plugin state
        self.enabled = False
        self.initialized = False

        # Menu items
        self.menu_id = None
        self.menu_items = {}

        logger.info("PythonInterface instance created")

    def XPluginStart(self):
        """
        Called when plugin is loaded by X-Plane.

        This is called once when X-Plane starts or when the plugin is reloaded.
        Perform initialization that should happen only once.

        Returns:
            Tuple of (Name, Signature, Description) or None on failure
        """
        xp.log("=" * 70)
        xp.log("XPlane ATC AI: Starting plugin...")
        xp.log("=" * 70)
        logger.info("XPluginStart called")

        try:
            # Load configuration
            xp.log("XPlane ATC AI: Loading configuration...")
            logger.info("Loading configuration")
            self.config = Config()
            xp.log(f"XPlane ATC AI: Configuration loaded (debug={self.config.get('app.debug')})")
            logger.info(f"Configuration loaded: {self.config.get('app.name')} v{self.config.get('app.version')}")

            # Initialize flight monitor (but don't start yet)
            xp.log("XPlane ATC AI: Initializing flight monitor...")
            logger.info("Initializing flight monitor")
            self.flight_monitor = FlightMonitor(self.config)
            xp.log("XPlane ATC AI: Flight monitor initialized")

            # Create menu
            xp.log("XPlane ATC AI: Creating menu...")
            self._create_menu()
            xp.log("XPlane ATC AI: Menu created")

            # Mark as initialized
            self.initialized = True

            xp.log("=" * 70)
            xp.log("XPlane ATC AI: Plugin started successfully!")
            xp.log("=" * 70)
            logger.info("Plugin started successfully")

            return self.Name, self.Sig, self.Desc

        except Exception as e:
            xp.log("=" * 70)
            xp.log(f"XPlane ATC AI: STARTUP FAILED!")
            xp.log(f"Error: {e}")
            xp.log("=" * 70)
            logger.error(f"Plugin startup failed: {e}", exc_info=True)
            return None

    def XPluginStop(self):
        """
        Called when plugin is unloaded by X-Plane.

        This is called once when X-Plane exits or when the plugin is reloaded.
        Clean up all resources here.
        """
        xp.log("XPlane ATC AI: Stopping plugin...")
        logger.info("XPluginStop called")

        try:
            # Disable if still enabled
            if self.enabled:
                self.XPluginDisable()

            # Clean up menu
            if self.menu_id:
                xp.destroyMenu(self.menu_id)
                self.menu_id = None
                xp.log("XPlane ATC AI: Menu destroyed")

            # Clean up flight monitor
            if self.flight_monitor:
                self.flight_monitor = None
                xp.log("XPlane ATC AI: Flight monitor cleaned up")

            xp.log("XPlane ATC AI: Plugin stopped successfully")
            logger.info("Plugin stopped successfully")

        except Exception as e:
            xp.log(f"XPlane ATC AI: Error during shutdown - {e}")
            logger.error(f"Error during shutdown: {e}", exc_info=True)

    def XPluginEnable(self):
        """
        Called when plugin is enabled.

        This can be called multiple times (e.g., when user toggles plugin
        in X-Plane's plugin manager). Start monitoring and services here.

        Returns:
            1 for success, 0 for failure
        """
        xp.log("XPlane ATC AI: Enabling plugin...")
        logger.info("XPluginEnable called")

        try:
            if not self.initialized:
                xp.log("XPlane ATC AI: Cannot enable - not initialized!")
                logger.error("Cannot enable - plugin not initialized")
                return 0

            if self.enabled:
                xp.log("XPlane ATC AI: Already enabled")
                logger.warning("Plugin already enabled")
                return 1

            # Start flight monitor
            if self.flight_monitor:
                xp.log("XPlane ATC AI: Starting flight monitor...")
                self.flight_monitor.start()
                xp.log("XPlane ATC AI: Flight monitor started")
                logger.info("Flight monitor started")

            # TODO: Start voice input system
            # TODO: Start ATC controller

            self.enabled = True
            xp.log("XPlane ATC AI: Plugin enabled successfully!")
            logger.info("Plugin enabled successfully")

            # Update menu
            self._update_menu()

            return 1

        except Exception as e:
            xp.log(f"XPlane ATC AI: Enable failed - {e}")
            logger.error(f"Enable failed: {e}", exc_info=True)
            return 0

    def XPluginDisable(self):
        """
        Called when plugin is disabled.

        This can be called multiple times. Stop all monitoring and services here,
        but keep the plugin loaded and ready to be re-enabled.
        """
        xp.log("XPlane ATC AI: Disabling plugin...")
        logger.info("XPluginDisable called")

        try:
            if not self.enabled:
                xp.log("XPlane ATC AI: Already disabled")
                logger.warning("Plugin already disabled")
                return

            # Stop flight monitor
            if self.flight_monitor:
                xp.log("XPlane ATC AI: Stopping flight monitor...")
                self.flight_monitor.stop()
                xp.log("XPlane ATC AI: Flight monitor stopped")
                logger.info("Flight monitor stopped")

            # TODO: Stop voice input system
            # TODO: Stop ATC controller

            self.enabled = False
            xp.log("XPlane ATC AI: Plugin disabled")
            logger.info("Plugin disabled")

            # Update menu
            self._update_menu()

        except Exception as e:
            xp.log(f"XPlane ATC AI: Disable failed - {e}")
            logger.error(f"Disable failed: {e}", exc_info=True)

    def XPluginReceiveMessage(self, inFromWho, inMessage, inParam):
        """
        Handle messages from X-Plane.

        This is called when X-Plane or other plugins send messages.
        Useful for responding to events like aircraft loaded, scenery loaded, etc.

        Args:
            inFromWho: ID of sender (X-Plane or another plugin)
            inMessage: Message ID
            inParam: Message parameter
        """
        # We don't handle any messages yet, but this is where you would
        # respond to events like:
        # - XPLM_MSG_PLANE_LOADED (when aircraft is loaded/changed)
        # - XPLM_MSG_AIRPORT_LOADED (when airport scenery is loaded)
        # - XPLM_MSG_SCENERY_LOADED (when scenery is loaded)
        pass

    # ========================================================================
    # MENU SYSTEM
    # ========================================================================

    def _create_menu(self):
        """
        Create the plugin menu in X-Plane.

        The menu is added to the Plugins menu and provides:
        - Enable/Disable toggle
        - Settings (future)
        - Debug info (future)
        """
        try:
            # Create main menu under Plugins menu
            plugins_menu = xp.findPluginsMenu()
            self.menu_id = xp.createMenu(
                "ATC AI",
                plugins_menu,
                0,  # Item number (0 = append to end)
                self._menu_callback,
                None  # Menu reference (passed to callback)
            )

            # Add menu items
            self.menu_items['toggle'] = xp.appendMenuItem(
                self.menu_id,
                "Enable" if not self.enabled else "Disable",
                0  # Item reference (passed to callback)
            )

            xp.appendMenuSeparator(self.menu_id)

            self.menu_items['status'] = xp.appendMenuItem(
                self.menu_id,
                "Status",
                1
            )

            self.menu_items['settings'] = xp.appendMenuItem(
                self.menu_id,
                "Settings (Coming Soon)",
                2
            )

            logger.info("Menu created successfully")

        except Exception as e:
            logger.error(f"Failed to create menu: {e}", exc_info=True)
            xp.log(f"XPlane ATC AI: Failed to create menu - {e}")

    def _menu_callback(self, menuRef, itemRef):
        """
        Handle menu item clicks.

        Args:
            menuRef: Reference to the menu (passed from createMenu)
            itemRef: Item reference number (from appendMenuItem)
        """
        try:
            if itemRef == 0:  # Toggle enable/disable
                if self.enabled:
                    self.XPluginDisable()
                else:
                    self.XPluginEnable()

            elif itemRef == 1:  # Status
                self._show_status()

            elif itemRef == 2:  # Settings
                xp.log("XPlane ATC AI: Settings menu not implemented yet")
                logger.info("Settings menu clicked (not implemented)")

        except Exception as e:
            logger.error(f"Menu callback error: {e}", exc_info=True)
            xp.log(f"XPlane ATC AI: Menu callback error - {e}")

    def _update_menu(self):
        """Update menu items based on current state."""
        try:
            if self.menu_id and 'toggle' in self.menu_items:
                # Update toggle text
                xp.setMenuItemName(
                    self.menu_id,
                    self.menu_items['toggle'],
                    "Disable" if self.enabled else "Enable"
                )
        except Exception as e:
            logger.error(f"Failed to update menu: {e}", exc_info=True)

    def _show_status(self):
        """Display current status in log."""
        try:
            xp.log("=" * 70)
            xp.log("XPlane ATC AI - STATUS")
            xp.log("=" * 70)
            xp.log(f"Plugin Version: {self.config.get('app.version')}")
            xp.log(f"Enabled: {self.enabled}")
            xp.log(f"Initialized: {self.initialized}")

            if self.flight_monitor:
                stats = self.flight_monitor.get_performance_stats()
                xp.log(f"Flight Monitor Running: {stats['running']}")
                xp.log(f"Updates: {stats['update_count']}")
                xp.log(f"Errors: {stats['error_count']}")
                xp.log(f"DataRefs Loaded: {stats['datarefs_loaded']}")
                xp.log(f"Update Rate: {stats['update_rate_hz']:.1f} Hz")

                # Show current state
                if stats['running']:
                    state = self.flight_monitor.get_state()
                    xp.log("")
                    xp.log("Current Flight State:")
                    xp.log(f"  Position: {state.latitude:.4f}, {state.longitude:.4f}")
                    xp.log(f"  Altitude: {state.altitude_msl:.0f} ft MSL")
                    xp.log(f"  Heading: {state.heading_true:.0f}°")
                    xp.log(f"  Ground Speed: {state.ground_speed:.0f} kt")
                    xp.log(f"  On Ground: {state.on_ground}")
                    xp.log(f"  COM1: {state.com1_frequency_mhz} MHz")

            xp.log("=" * 70)
            logger.info("Status displayed in X-Plane log")

        except Exception as e:
            logger.error(f"Failed to show status: {e}", exc_info=True)
            xp.log(f"XPlane ATC AI: Error showing status - {e}")


# ============================================================================
# PLUGIN INSTANCE
# ============================================================================

# This is required by XPPython3
# The instance must be named "PythonInterface" at module level
# XPPython3 will call methods on this instance
PythonInterface = PythonInterface()
