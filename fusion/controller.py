import queue
import threading
import time
import config
from utils.logger import logger
from desktop.controller import DesktopController
from android.adb_controller import ADBController

class FusionController:
    """
    Centralized Multimodal Fusion Engine. Runs in its own thread,
    consuming a thread-safe Queue, resolving input conflicts (giving voice priority over gesture),
    applying temporal deduplication cooldowns, and routing commands to target hardware controllers.
    """
    def __init__(self, event_queue):
        self.event_queue = event_queue
        self.desktop_controller = DesktopController()
        self.adb_controller = ADBController()
        
        self.target_mode = config.DEFAULT_TARGET_MODE  # "Desktop" or "Android"
        self.is_running = False
        self.thread = None
        
        # State tracking for conflict resolution & cooldowns
        self.last_command = None
        self.last_command_time = 0.0
        self.last_voice_command_time = 0.0
        
        # Gesture to command translation dictionary
        self.gesture_translation = {
            "Open Palm": "Play/Pause",
            "Closed Fist": "Stop",
            "Swipe Left": "Previous",
            "Swipe Right": "Next",
            "Two Fingers Up": "Volume Up",
            "Two Fingers Down": "Volume Down",
            "Thumbs Up": "Accept",
            "Thumbs Down": "Reject"
        }
        
        # GUI callback for updating status panels
        self.on_dispatch_callback = None

    def set_target_mode(self, mode):
        """Sets target routing destination: 'Desktop' or 'Android'."""
        if mode in ["Desktop", "Android"]:
            self.target_mode = mode
            logger.info(f"Fusion Engine target mode set to: {mode}")

    def register_callback(self, callback):
        """Registers a GUI callback triggered whenever a command is dispatched."""
        self.on_dispatch_callback = callback

    def start(self):
        """Launches the fusion consumer loop in a separate thread."""
        self.is_running = True
        self.thread = threading.Thread(
            target=self._run_loop,
            name="FusionEngineThread",
            daemon=True
        )
        self.thread.start()
        logger.info("Multimodal Fusion Engine thread started.")

    def _run_loop(self):
        """Background thread loop consuming events from the queue."""
        while self.is_running:
            try:
                # Blocks with timeout to allow clean shutdown checks
                # queue stores: (priority, source, raw_command, timestamp)
                priority, source, raw_cmd, timestamp = self.event_queue.get(timeout=0.2)
                
                # 1. Translate gesture if necessary
                command = raw_cmd
                if source == "gesture":
                    command = self.gesture_translation.get(raw_cmd, "None")
                    if command == "None":
                        self.event_queue.task_done()
                        continue
                
                # 2. Update voice command time tracker
                if source == "voice":
                    self.last_voice_command_time = timestamp
                
                # 3. Apply Temporal Priority Conflict Resolution
                # If a gesture event arrives within TEMPORAL_RESOLUTION_WINDOW of a voice event,
                # discard the gesture since voice has priority (Voice = 2, Gesture = 1)
                if source == "gesture":
                    if timestamp - self.last_voice_command_time < config.TEMPORAL_RESOLUTION_WINDOW:
                        logger.info(
                            f"Fusion Engine: Discarded gesture \"{raw_cmd}\" -> \"{command}\" "
                            f"due to temporal priority override (Voice active)."
                        )
                        self.event_queue.task_done()
                        continue

                # 4. Cooldown Deduplication
                # Prevent rapid duplicate command execution
                if command == self.last_command:
                    if timestamp - self.last_command_time < config.FUSION_COOLDOWN:
                        logger.debug(f"Fusion Engine: Ignored duplicate \"{command}\" (cooldown active).")
                        self.event_queue.task_done()
                        continue

                # Update execution states
                self.last_command = command
                self.last_command_time = timestamp
                
                # 5. Dispatch command to correct target controller
                logger.info(f"Fusion Engine Routing command: \"{command}\" from {source.upper()} to {self.target_mode.upper()}")
                
                success = False
                if self.target_mode == "Desktop":
                    success = self.desktop_controller.execute_action(command)
                elif self.target_mode == "Android":
                    success = self.adb_controller.execute_action(command)
                
                # 6. Inform GUI of dispatched action
                if success and self.on_dispatch_callback:
                    self.on_dispatch_callback(source, command)
                
                self.event_queue.task_done()

            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Error in Fusion Engine processing loop: {e}")

    def stop(self):
        """Shuts down the background execution loop."""
        logger.info("Stopping Fusion Engine thread...")
        self.is_running = False
        if self.thread:
            self.thread.join(timeout=1.0)
            self.thread = None
        logger.info("Fusion Engine thread stopped.")
