# NEUVEXON – MultiModal Android & Desktop Control System

NEUVEXON is a complete, hands-free end-to-end control system that allows users to control both Android devices and desktop computers using real-time hand gestures and voice commands. 

Built using a modular multi-threaded architecture in Python, the system combines MediaPipe's high-fidelity computer vision tracking with background Speech Recognition, PyAutoGUI desktop scripting, and an asynchronous ADB (Android Debug Bridge) controller, governed by an event-driven Multimodal Fusion Engine.

---

## Key Features

1. **Cyberpunk Tkinter GUI Dashboard**: Highly polished dark theme (#0a0e1a base, #00f5d4 teal accents) featuring live camera streaming with neon joint-drawings, large HUD status readouts, and a real-time system logs console.
2. **Robust Hand Gesture Recognition**: Orientation and scale invariant classification based on geometric joint expansion ratios and dynamic temporal-swipe tracking.
3. **Background Voice Listening**: Non-blocking microphone listener utilizing continuous calibration and fuzzy matching for native system calls.
4. **Multimodal Fusion Engine**: Decodes gesture and voice events concurrently. Employs a temporal resolution model giving Voice (Priority 2) precedence over Gestures (Priority 1) during simultaneous executions, plus dynamic cooldown deduplication.
5. **Universal Desktop & Android ADB Wrappers**: Integrates hardware keys, shell inputs, system hotkeys, and app package launching. Employs a fail-safe simulated fallback if no Android device or ADB path is found.

---

## Project Structure

```
NEUVEXON/
├── main.py               # Main application entry point
├── config.py             # Centralized global constants & styling variables
├── requirements.txt      # Pinned project dependencies
├── README.md             # Setup guide and user documentation
├── gesture/
│   ├── detector.py       # Camera pipeline and MediaPipe coordinates extraction
│   └── classifier.py     # Static & dynamic gesture classification logic
├── voice/
│   └── recognizer.py     # Background voice listener thread
├── desktop/
│   └── controller.py     # PyAutoGUI desktop command automation
├── android/
│   └── adb_controller.py # Subprocess ADB wrapper & simulation engine
├── fusion/
│   └── controller.py     # Multimodal Fusion engine (Priority & Deduplication)
├── gui/
│   └── dashboard.py      # Tkinter frontend & background thread orchestrator
└── utils/
    └── logger.py         # Thread-safe Singleton logger with UI queue publishing
```

---

## Installation & Setup

### 1. Prerequisites
Ensure you have **Python 3.8 to 3.11** installed on your system. 

#### A. Install ADB (Android Debug Bridge)
To control your Android device, ADB must be installed and added to your operating system's PATH.
- **Windows**: Download the [Platform Tools for Windows](https://developer.android.com/tools/releases/platform-tools). Unzip to a directory (e.g. `C:\adb`) and add `C:\adb` to your system environment variables PATH.
- **macOS**: Install via Homebrew: `brew install android-platform-tools`
- **Linux**: Install via apt: `sudo apt install adb`

#### B. Configure Android Device
1. Open **Settings** on your Android device.
2. Go to **About Phone** and tap **Build Number** 7 times to enable Developer Options.
3. Return to Settings -> System -> **Developer Options** and turn on **USB Debugging**.
4. Connect the phone to your computer via USB. Authorize/trust the computer when prompted on the phone screen.

---

### 2. Install Project Dependencies
Run the following command in your terminal inside the project directory:
```bash
pip install -r requirements.txt
```

#### Windows PyAudio Troubleshooting:
If installing `pyaudio` fails on Windows, install it using precompiled wheels:
```bash
pip install pipwin
pipwin install pyaudio
```
Alternatively, download the appropriate wheel for your Python version from [Unofficial Windows Binaries for Python Extension Packages](https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio) and install it directly:
```bash
pip install PyAudio-0.2.11-cp39-cp39-win_amd64.whl
```

---

### 3. Running the Application
Spin up the main GUI using:
```bash
python main.py
```

---

## Gesture Control Reference

All gestures are analyzed relative to the camera image. Make sure your hand is fully visible to the webcam.

| Hand Gesture | Control Command | Action Triggered |
| :--- | :--- | :--- |
| **Open Palm** | `Play/Pause` | Toggles media playback (Space/Play-Pause Key) |
| **Closed Fist** | `Stop` | Halts media playback |
| **Swipe Left** | `Previous` | Plays previous track / Simulates left drag on Android |
| **Swipe Right** | `Next` | Plays next track / Simulates right drag on Android |
| **Two Fingers Up** | `Volume Up` | Increments system volume level |
| **Two Fingers Down**| `Volume Down` | Decrements system volume level |
| **Thumbs Up** | `Accept` | Submits input / Virtual **Enter** key |
| **Thumbs Down** | `Reject` | Cancels window / Virtual **Escape** key / Back button |

---

## Voice Control Reference

| Speak Command | Desktop Target Action | Android Target Action |
| :--- | :--- | :--- |
| `"open chrome"` | Launches Google Chrome / Default Browser | Launches Android Google Chrome app |
| `"open whatsapp"`| *(Not mapped on desktop)* | Launches WhatsApp (`com.whatsapp`) |
| `"open youtube"` | *(Not mapped on desktop)* | Launches YouTube (`com.google.android.youtube`) |
| `"close window"` | Closes active application (`Alt+F4`) | *(Not mapped on Android)* |
| `"minimize"` | Minimizes active application (`Win+Down`)| *(Not mapped on Android)* |
| `"scroll up"` | Scrolls active desktop viewport up | *(Not mapped on Android)* |
| `"scroll down"` | Scrolls active desktop viewport down | *(Not mapped on Android)* |
| `"home"` | *(Not mapped on desktop)* | Navigates to Home screen (`KEYCODE_HOME`) |
| `"back"` | *(Not mapped on desktop)* | Simulates Back button press (`KEYCODE_BACK`)|
| `"volume up"` | Raises system volume key | Sends physical Volume Up event |
| `"volume down"` | Lowers system volume key | Sends physical Volume Down event |
| `"shutdown"` | Safely minimizes windows (Simulated) | *(Not mapped on Android)* |

---

## Multimodal Conflict Resolution (Fusion Engine)

The system manages overlapping instructions using the following robust guidelines:
- **Priority Weights**: **Voice commands are assigned Priority 2**, while **Hand Gestures are assigned Priority 1**.
- **Temporal Resolution Window**: If a gesture is registered within **0.5 seconds** after a voice command, the fusion engine rejects the gesture to prevent unwanted double activations (e.g. if the user says *"volume up"* and accidentally performs an *"Open Palm"* gesture, only the voice action executes).
- **Deduplication Cooldown**: A sliding cooldown window of **0.5 seconds** blocks fast duplicate actions of the exact same command.

---

## Cross-Platform Notes

- **Windows 10/11 (Primary Target)**: Supported out-of-the-box. Uses native keyboard/mouse events.
- **macOS**: System accessibility permissions must be granted to the terminal or IDE running Python to enable PyAutoGUI key/mouse injections.
- **Linux (Ubuntu/Debian)**: Requires `scrot` and `xdotool` packages to run mouse movements:
  ```bash
  sudo apt-get install scrot xdotool
  ```

---

## Troubleshooting

### 1. The GUI opens, but webcam feed shows "System Offline"
- Make sure no other application (Zoom, Teams, Discord) is currently using your webcam.
- Verify `CAMERA_ID` in `config.py` is correct (change to `1` or `2` if using an external USB webcam).

### 2. Speech recognition is not picking up commands
- Ensure a functioning microphone is connected and set as the default recording device in OS settings.
- Adjust `SPEECH_ENERGY_THRESHOLD` in `config.py` to a higher number (e.g., `500`) if in a noisy environment, or a lower number (e.g., `150`) if in a quiet office.

### 3. ADB does not detect device
- Make sure Developer Options -> USB Debugging is turned on.
- Check the connection by running `adb devices` in your console. If it returns an unauthorized prompt, check your phone screen for authorization requests.
- When no device is connected, NEUVEXON seamlessly executes mock simulation logging so you can still fully test and interact with the software dashboard!
