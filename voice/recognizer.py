import time
import speech_recognition as sr
import config
from utils.logger import logger

class VoiceRecognizer:
    """
    Handles continuous background microphone listening, converting voice signals
    into textual commands, and putting recognized commands into the Fusion Queue.
    """
    def __init__(self, command_queue):
        self.command_queue = command_queue
        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = config.SPEECH_ENERGY_THRESHOLD
        self.recognizer.pause_threshold = config.SPEECH_PAUSE_THRESHOLD
        
        self.microphone = None
        self.stop_listening_fn = None
        self.is_active = False
        
        # Valid commands list
        self.desktop_commands = [
            "open chrome", "close window", "minimize", 
            "scroll up", "scroll down", "shutdown"
        ]
        self.android_commands = [
            "open whatsapp", "open youtube", "home", 
            "back", "volume up", "volume down"
        ]
        self.all_commands = self.desktop_commands + self.android_commands

        # Attempt PyAudio mic initialization
        try:
            self.microphone = sr.Microphone()
            logger.info("Speech Recognition Microphone successfully initialized.")
        except Exception as e:
            logger.warning(
                f"Microphone initialization failed. Voice commands will be unavailable. "
                f"Verify PyAudio installation and microphone connections. Error: {e}"
            )

    def start(self, on_command_callback=None):
        """
        Calibrates for ambient noise and spawns a background listener thread.
        on_command_callback: optional callback to update GUI labels instantly.
        """
        if not self.microphone:
            logger.warning("Cannot start voice recognition: Microphone not available.")
            return False

        try:
            logger.info("Calibrating microphone for ambient noise (1 second)...")
            with self.microphone as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=1.0)
            logger.info(f"Microphone calibrated. Energy threshold set to: {self.recognizer.energy_threshold:.1f}")

            # Define background callback
            def bg_callback(recognizer, audio):
                try:
                    logger.debug("Processing speech audio frame in background...")
                    transcript = recognizer.recognize_google(audio, language=config.SPEECH_LANGUAGE)
                    transcript_lower = transcript.strip().lower()
                    logger.info(f"Voice Transcribed: \"{transcript}\"")
                    
                    if on_command_callback:
                        on_command_callback(transcript)

                    # Check for command matches
                    matched_cmd = self._parse_command(transcript_lower)
                    if matched_cmd:
                        logger.info(f"Matched Voice Command: \"{matched_cmd}\"")
                        # Push to fusion queue: (priority, source, command, timestamp)
                        # High priority for voice = 2
                        self.command_queue.put((2, "voice", matched_cmd, time.time()))
                    else:
                        logger.debug(f"Unmatched transcript: \"{transcript_lower}\"")

                except sr.UnknownValueError:
                    logger.debug("Speech recognition could not understand audio.")
                except sr.RequestError as e:
                    logger.error(f"Speech recognition service request error: {e}")
                except Exception as e:
                    logger.error(f"Error in speech recognition background callback: {e}")

            # Start background listener
            self.stop_listening_fn = self.recognizer.listen_in_background(self.microphone, bg_callback)
            self.is_active = True
            logger.info("Background voice recognizer thread successfully started.")
            return True
        except Exception as e:
            logger.error(f"Failed to start background voice listening: {e}")
            self.is_active = False
            return False

    def _parse_command(self, transcript):
        """
        Fuzzy matches the transcript against valid commands.
        Prioritizes complete matching, fallbacks to substring matches.
        """
        # Exact/Full match check
        for cmd in self.all_commands:
            if transcript == cmd:
                return cmd

        # Substring / Containment match check
        # e.g., "please open chrome now" matches "open chrome"
        for cmd in self.all_commands:
            if cmd in transcript:
                return cmd

        # Special short synonyms mapping
        synonyms = {
            "go home": "home",
            "go back": "back",
            "louder": "volume up",
            "quieter": "volume down",
            "turn up": "volume up",
            "turn down": "volume down"
        }
        for syn, cmd in synonyms.items():
            if syn in transcript:
                return cmd

        return None

    def stop(self):
        """Gracefully terminates background listening."""
        if self.stop_listening_fn:
            logger.info("Stopping background voice recognizer...")
            self.stop_listening_fn(wait_for_stop=False)
            self.stop_listening_fn = None
        self.is_active = False
        logger.info("Voice recognizer stopped.")
