import subprocess
import config
from utils.logger import logger

class ADBController:
    """
    Subprocess-based wrapper for Android Debug Bridge (ADB).
    Enables programmatic navigation, key events, touch, and app launching.
    Falls back gracefully to logging/simulated mode if ADB is missing or disconnected.
    """
    def __init__(self):
        self.adb_path = config.ADB_PATH
        self.adb_available = False
        self.device_connected = False
        self.check_status()

    def _run_cmd(self, args):
        """Runs an ADB shell command and captures stdout/stderr."""
        cmd = [self.adb_path] + args
        try:
            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=3.0  # Safe timeout to prevent hanging the system
            )
            if result.returncode == 0:
                return True, result.stdout.strip()
            else:
                return False, result.stderr.strip()
        except FileNotFoundError:
            return False, "ADB_NOT_FOUND"
        except subprocess.TimeoutExpired:
            return False, "TIMEOUT"
        except Exception as e:
            return False, str(e)

    def check_status(self):
        """
        Detects if ADB is installed in the system PATH and if
        at least one Android device is actively connected.
        """
        # 1. Check if ADB is in PATH
        success, output = self._run_cmd(["version"])
        if not success:
            if output == "ADB_NOT_FOUND":
                logger.warning("ADB executable was not found. Please add adb to your system PATH.")
            self.adb_available = False
            self.device_connected = False
            return False

        self.adb_available = True

        # 2. Check for connected devices
        success, output = self._run_cmd(["devices"])
        if success:
            lines = output.splitlines()
            # The first line is header "List of devices attached"
            connected = []
            for line in lines[1:]:
                if line.strip() and "device" in line:
                    parts = line.split()
                    if len(parts) >= 2 and parts[1] == "device":
                        connected.append(parts[0])
            
            if connected:
                self.device_connected = True
                logger.info(f"Connected Android device detected: {connected[0]}")
                return True

        self.device_connected = False
        logger.warning("No connected Android device was detected via ADB.")
        return False

    def execute_action(self, action_name):
        """
        Routes the unified system action to the appropriate ADB/shell sequence.
        """
        action_name_lower = action_name.lower()
        logger.info(f"[ADBController] Processing Android action: \"{action_name}\"")

        # Refresh device connection status to respond to hotplugging
        self.check_status()

        if not self.adb_available or not self.device_connected:
            # GRACEFUL SIMULATION FALLBACK
            logger.info(f"[ADBController] [SIMULATION] Executing: \"{action_name}\" on Mock Android Device.")
            return self._simulate_action(action_name_lower)

        try:
            # 1. Core navigation & system keys
            if action_name_lower == "home":
                return self.send_keyevent(3)  # KEYCODE_HOME
            elif action_name_lower == "back" or action_name_lower == "reject":
                return self.send_keyevent(4)  # KEYCODE_BACK
            elif action_name_lower == "volume up" or action_name_lower == "volume_up":
                return self.send_keyevent(24) # KEYCODE_VOLUME_UP
            elif action_name_lower == "volume down" or action_name_lower == "volume_down":
                return self.send_keyevent(25) # KEYCODE_VOLUME_DOWN

            # 2. Playback / Gesture mappings
            elif action_name_lower == "play/pause" or action_name_lower == "play" or action_name_lower == "pause":
                return self.send_keyevent(85) # KEYCODE_MEDIA_PLAY_PAUSE
            elif action_name_lower == "stop":
                return self.send_keyevent(86) # KEYCODE_MEDIA_STOP
            elif action_name_lower == "previous" or action_name_lower == "prev" or action_name_lower == "swipe left":
                # Media previous or Swipe Left simulation
                self.send_keyevent(88) # KEYCODE_MEDIA_PREVIOUS
                return self.swipe(800, 500, 200, 500, 300) # Swipe left on screen
            elif action_name_lower == "next" or action_name_lower == "swipe right":
                # Media next or Swipe Right simulation
                self.send_keyevent(87) # KEYCODE_MEDIA_NEXT
                return self.swipe(200, 500, 800, 500, 300) # Swipe right on screen

            # 3. Application launching
            elif action_name_lower == "open whatsapp":
                return self.launch_app(config.ANDROID_APPS["whatsapp"])
            elif action_name_lower == "open youtube":
                return self.launch_app(config.ANDROID_APPS["youtube"])
            elif action_name_lower == "open chrome":
                return self.launch_app(config.ANDROID_APPS["chrome"])
            
            # 4. Confirmation actions
            elif action_name_lower == "accept":
                return self.send_keyevent(66) # KEYCODE_ENTER

            else:
                logger.warning(f"[ADBController] Action \"{action_name}\" is not mapped.")
                return False

        except Exception as e:
            logger.error(f"[ADBController] Error executing \"{action_name}\": {e}")
            return False

    def send_keyevent(self, keycode):
        """Sends a physical hardware keyevent to the Android device."""
        logger.debug(f"ADB: Sending Keyevent {keycode}")
        success, output = self._run_cmd(["shell", "input", "keyevent", str(keycode)])
        return success

    def launch_app(self, package_name):
        """
        Launches an application by its package name using a robust Android
        monkey tool command (does not require knowing MainActivity class name).
        """
        logger.info(f"ADB: Launching app package: {package_name}")
        # Run monkey command to spin up the launcher activity
        cmd_args = ["shell", "monkey", "-p", package_name, "-c", "android.intent.category.LAUNCHER", "1"]
        success, output = self._run_cmd(cmd_args)
        if success:
            logger.info(f"App package {package_name} launched successfully.")
        else:
            logger.error(f"Failed to launch app package {package_name}: {output}")
        return success

    def tap(self, x, y):
        """Simulates a tap at (x, y) coordinates."""
        logger.debug(f"ADB: Tapping at ({x}, {y})")
        success, output = self._run_cmd(["shell", "input", "tap", str(x), str(y)])
        return success

    def swipe(self, x1, y1, x2, y2, duration_ms=300):
        """Simulates a drag/swipe from (x1, y1) to (x2, y2)."""
        logger.debug(f"ADB: Swiping from ({x1}, {y1}) to ({x2}, {y2}) over {duration_ms}ms")
        success, output = self._run_cmd(["shell", "input", "swipe", str(x1), str(y1), str(x2), str(y2), str(duration_ms)])
        return success

    def _simulate_action(self, action_name):
        """Logs simulated device activity when no device is connected."""
        # Simple local simulator delay mapping
        logger.debug(f"[ADBController] [MOCK] Command success confirmation for \"{action_name}\"")
        return True
