import os

# --- General System Settings ---
DEFAULT_TARGET_MODE = "Desktop"  # Options: "Desktop" or "Android"

# --- Camera & Gesture Detection Settings ---
CAMERA_ID = 0
FRAME_WIDTH = 640
FRAME_HEIGHT = 480
GESTURE_COOLDOWN = 0.8  # Cooldown between matching gestures (seconds)

# Hysteresis and Swipe configuration
SWIPE_THRESHOLD = 0.12       # Minimum X-axis travel (relative to image width) to qualify as a swipe
SWIPE_MAX_Y_TRAVEL = 0.08    # Maximum allowed vertical deviation (relative to image height) to avoid diagonal swipes
SWIPE_FRAME_WINDOW = 10      # Number of frames to track movement direction

# --- Voice Recognition Settings ---
SPEECH_ENERGY_THRESHOLD = 300  # Default noise energy threshold (auto-adjusts dynamically)
SPEECH_PAUSE_THRESHOLD = 0.8    # Seconds of silence that register as end of phrase
SPEECH_LANGUAGE = "en-US"

# --- Application Mappings ---
# Android package names for launching via ADB
ANDROID_APPS = {
    "whatsapp": "com.whatsapp",
    "youtube": "com.google.android.youtube",
    "chrome": "com.android.chrome"
}

# Desktop executable mappings / browser search fallbacks
DESKTOP_CHROME_CMD = "chrome"
FALLBACK_WEB_URL = "https://www.google.com"

# --- Keyboard and Mouse Control Settings ---
MOUSE_SPEED_MULTIPLIER = 15
KEYPRESS_DELAY = 0.1

# --- Multimodal Fusion Settings ---
FUSION_COOLDOWN = 0.5  # Prevent rapid duplicate command execution (seconds)
TEMPORAL_RESOLUTION_WINDOW = 0.5  # Window to resolve conflicts (seconds)

# --- Path Configurations ---
LOG_DIR = os.path.join(os.getcwd(), "logs")
LOG_FILE = os.path.join(LOG_DIR, "neuvexon.log")

# --- ADB (Android Debug Bridge) Configuration ---
ADB_PATH = "adb"  # Relies on system PATH, can be absolute path if custom-installed

# --- Premium Theme Colors (Dark Cyberpunk / Glassmorphism theme) ---
COLOR_BG = "#0a0e1a"          # Very deep dark blue background
COLOR_PANEL_BG = "#121b2d"    # Deep blue-gray card background
COLOR_TEXT_PRIMARY = "#ffffff"# Clean white
COLOR_TEXT_MUTED = "#8b9bb4"  # Muted silver
COLOR_ACCENT = "#00f5d4"      # Bright neon teal/cyan
COLOR_ACCENT_HOVER = "#00d4b8"# Hover state for teal
COLOR_SUCCESS = "#2ed573"     # Vivid success green
COLOR_WARNING = "#ffa502"     # Amber/yellow
COLOR_DANGER = "#ff4757"      # Vibrant red
