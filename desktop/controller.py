import os
import subprocess
import webbrowser
import pyautogui
import config
from utils.logger import logger

# PyAutoGUI safety configuration
pyautogui.FAILSAFE = True  # Move mouse to corner to abort operations
pyautogui.PAUSE = config.KEYPRESS_DELAY  # Small delay between actions

class DesktopController:
    """
    Executes automation tasks on the local Windows/macOS/Linux desktop environment
    using PyAutoGUI and subprocesses.
    """
    def __init__(self):
        logger.info("Desktop Controller successfully initialized.")

    def execute_action(self, action_name):
        """
        Routes and runs desktop actions based on command name.
        """
        logger.info(f"[DesktopController] Executing: \"{action_name}\"")
        action_name_lower = action_name.lower()

        try:
            # 1. Media and Volume control
            if action_name_lower == "play/pause" or action_name_lower == "play" or action_name_lower == "pause":
                pyautogui.press("playpause")
                logger.debug("Pressed media key: PLAY/PAUSE")
            elif action_name_lower == "stop":
                pyautogui.press("stop")
                logger.debug("Pressed media key: STOP")
            elif action_name_lower == "previous" or action_name_lower == "prev":
                pyautogui.press("prevtrack")
                logger.debug("Pressed media key: PREVIOUS")
            elif action_name_lower == "next":
                pyautogui.press("nexttrack")
                logger.debug("Pressed media key: NEXT")
            elif action_name_lower == "volume up" or action_name_lower == "volume_up":
                pyautogui.press("volumeup")
                logger.debug("Pressed key: VOLUME_UP")
            elif action_name_lower == "volume down" or action_name_lower == "volume_down":
                pyautogui.press("volumedown")
                logger.debug("Pressed key: VOLUME_DOWN")

            # 2. General confirmation actions
            elif action_name_lower == "accept":
                pyautogui.press("enter")
                logger.debug("Pressed key: ENTER")
            elif action_name_lower == "reject":
                pyautogui.press("escape")
                logger.debug("Pressed key: ESCAPE")

            # 3. Voice navigation / Windows adjustments
            elif action_name_lower == "open chrome":
                self.open_chrome()
            elif action_name_lower == "close window":
                pyautogui.hotkey("alt", "f4")
                logger.debug("Executed hotkey: Alt+F4")
            elif action_name_lower == "minimize":
                pyautogui.hotkey("win", "down")
                logger.debug("Executed hotkey: Win+Down")
            elif action_name_lower == "scroll up":
                pyautogui.scroll(250)
                logger.debug("Executed mouse scroll UP")
            elif action_name_lower == "scroll down":
                pyautogui.scroll(-250)
                logger.debug("Executed mouse scroll DOWN")
            elif action_name_lower == "shutdown":
                self.safe_shutdown()

            else:
                logger.warning(f"[DesktopController] Action \"{action_name}\" is not supported.")
                return False

            return True

        except Exception as e:
            logger.error(f"[DesktopController] Failed to execute \"{action_name}\": {e}")
            return False

    def open_chrome(self):
        """
        Attempts to launch Google Chrome. Uses subprocess command first,
        and falls back to webbrowser library if Chrome is not in PATH.
        """
        logger.info("Opening Google Chrome...")
        try:
            # Try launching chrome as subprocess
            subprocess.Popen([config.DESKTOP_CHROME_CMD], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            logger.info("Google Chrome launched successfully via subprocess.")
        except FileNotFoundError:
            logger.warning("Chrome executable not found in system PATH. Falling back to default browser.")
            # Fallback to python webbrowser opening default browser
            webbrowser.open(config.FALLBACK_WEB_URL)
            logger.info(f"Opened fallback web browser targeting: {config.FALLBACK_WEB_URL}")
        except Exception as e:
            logger.error(f"Error launching web browser: {e}")

    def move_mouse(self, dx, dy):
        """Moves mouse relatively by dx and dy pixels."""
        try:
            pyautogui.moveRel(dx * config.MOUSE_SPEED_MULTIPLIER, dy * config.MOUSE_SPEED_MULTIPLIER)
        except Exception as e:
            logger.error(f"Error moving mouse: {e}")

    def click_mouse(self, button='left'):
        """Performs a mouse click at current cursor position."""
        try:
            pyautogui.click(button=button)
            logger.debug(f"Performed mouse click: {button}")
        except Exception as e:
            logger.error(f"Error executing mouse click: {e}")

    def safe_shutdown(self):
        """
        Performs a simulated desktop shutdown sequence for safety, rather than
        powering off the developer's computer.
        """
        logger.warning("SHUTDOWN REQUESTED! Performing safe simulation sequence.")
        # Minimize all windows to show desktop (Win + D)
        pyautogui.hotkey("win", "d")
        # Log out simulation message
        logger.info("System Shutdown SIMULATED successfully. All windows minimized, returning to Desktop.")
