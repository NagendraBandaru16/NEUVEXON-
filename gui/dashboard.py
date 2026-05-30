import tkinter as tk
from tkinter import scrolledtext
from PIL import Image, ImageTk
import cv2
import threading
import queue
import time
import config
from utils.logger import logger, gui_log_queue
from gesture.detector import GestureDetector
from voice.recognizer import VoiceRecognizer
from fusion.controller import FusionController

class CameraThread(threading.Thread):
    """
    Background thread dedicated to capturing video frames, running gesture detection,
    and pushing frames and gesture events to their respective queues without lagging the GUI.
    """
    def __init__(self, event_queue, frame_queue):
        super().__init__(name="CameraCaptureThread", daemon=True)
        self.event_queue = event_queue
        self.frame_queue = frame_queue
        self.detector = None
        self.cap = None
        self.is_running = False
        self.fps = 0.0

    def run(self):
        self.is_running = True
        self.detector = GestureDetector()
        
        logger.info(f"Opening camera ID {config.CAMERA_ID}...")
        self.cap = cv2.VideoCapture(config.CAMERA_ID)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)
        
        if not self.cap.isOpened():
            logger.error("Could not open webcam. Disabling gesture recognition.")
            self.is_running = False
            self.detector.close()
            return

        frame_count = 0
        start_time = time.time()

        while self.is_running:
            ret, frame = self.cap.read()
            if not ret or frame is None:
                time.sleep(0.01)
                continue

            # Mirror the frame horizontally for intuitive self-viewing
            frame = cv2.flip(frame, 1)

            # Process frame for gestures and overlays
            annotated_frame, gesture_name = self.detector.process_frame(frame)
            
            # If a gesture is active, push to fusion queue: (priority, source, command, timestamp)
            # Low priority for gesture = 1
            if gesture_name and gesture_name != "None":
                self.event_queue.put((1, "gesture", gesture_name, time.time()))

            # Convert BGR frame to RGB for Tkinter rendering
            rgb_frame = cv2.cvtColor(annotated_frame, cv2.COLOR_BGR2RGB)
            resized_rgb = cv2.resize(rgb_frame, (480, 360))

            # Push latest frame to GUI rendering queue (keep queue size = 1 to prevent lag)
            try:
                # Discard stale frame if full
                self.frame_queue.get_nowait()
            except queue.Empty:
                pass
            
            self.frame_queue.put((resized_rgb, gesture_name))

            # FPS calculation
            frame_count += 1
            now = time.time()
            if now - start_time >= 1.0:
                self.fps = frame_count / (now - start_time)
                frame_count = 0
                start_time = now

        # Clean exit
        if self.cap:
            self.cap.release()
        if self.detector:
            self.detector.close()
        logger.info("Camera capture thread stopped successfully.")

    def stop(self):
        self.is_running = False


class NeuvexonDashboard:
    """
    Premium Dark Theme Tkinter UI Dashboard. Coordinates threads, logs,
    and device target routing.
    """
    def __init__(self, root):
        self.root = root
        self.root.title("NEUVEXON - MultiModal Control System")
        self.root.geometry("1080x720")
        self.root.configure(bg=config.COLOR_BG)
        self.root.resizable(False, False)

        # Threading Queues
        self.event_queue = queue.Queue()
        self.frame_queue = queue.Queue(maxsize=1)

        # System Controllers
        self.fusion = FusionController(self.event_queue)
        self.voice = VoiceRecognizer(self.event_queue)
        self.camera_thread = None

        # Link fusion callbacks to UI
        self.fusion.register_callback(self._on_action_dispatched)

        # Inter-thread UI State variables
        self.target_mode_var = tk.StringVar(value=config.DEFAULT_TARGET_MODE)
        self.adb_status_var = tk.StringVar(value="Checking...")
        self.gesture_status_var = tk.StringVar(value="None")
        self.voice_status_var = tk.StringVar(value="None")
        self.fps_status_var = tk.StringVar(value="0.0 FPS")
        self.system_running = False

        # Initialize Layout and Components
        self._build_ui()

        # Set closing protocol
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Start background check loops
        self._poll_logs_loop()
        self._poll_frame_loop()
        self._check_adb_status_loop()

        logger.info("GUI Dashboard loaded successfully.")

    def _build_ui(self):
        """Builds a beautiful modern cyberpunk UI with custom alignments."""
        # --- HEADER PANEL ---
        header_frame = tk.Frame(self.root, bg=config.COLOR_BG, height=70)
        header_frame.pack(fill=tk.X, padx=25, pady=(15, 5))
        header_frame.pack_propagate(False)

        title_label = tk.Label(
            header_frame,
            text="NEUVEXON",
            font=("Segoe UI", 26, "bold"),
            fg=config.COLOR_ACCENT,
            bg=config.COLOR_BG
        )
        title_label.pack(side=tk.LEFT)

        subtitle_label = tk.Label(
            header_frame,
            text="• MultiModal Android & Desktop Control",
            font=("Segoe UI", 12, "italic"),
            fg=config.COLOR_TEXT_MUTED,
            bg=config.COLOR_BG
        )
        subtitle_label.pack(side=tk.LEFT, padx=10, pady=(12, 0))

        # --- MAIN DIVISION PANELS ---
        main_container = tk.Frame(self.root, bg=config.COLOR_BG)
        main_container.pack(fill=tk.BOTH, expand=True, padx=25, pady=10)

        # Left Column Frame (Webcam & Controls)
        left_frame = tk.Frame(main_container, bg=config.COLOR_BG, width=500)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=False, padx=(0, 15))
        left_frame.pack_propagate(False)

        # Right Column Frame (Status HUD & Logs)
        right_frame = tk.Frame(main_container, bg=config.COLOR_BG)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        # --- LEFT PANEL CONTENTS ---
        # 1. Camera Canvas Wrapper
        cam_card = tk.Frame(left_frame, bg=config.COLOR_PANEL_BG, highlightbackground=config.COLOR_ACCENT, highlightthickness=1)
        cam_card.pack(fill=tk.BOTH, pady=(0, 15))
        
        self.cam_canvas = tk.Canvas(cam_card, width=480, height=360, bg="#05070d", bd=0, highlightthickness=0)
        self.cam_canvas.pack(padx=10, pady=10)
        self.cam_canvas.create_text(240, 180, text="System Offline", fill=config.COLOR_TEXT_MUTED, font=("Segoe UI", 16))

        # 2. Controls Panel Card
        ctrl_card = tk.Frame(left_frame, bg=config.COLOR_PANEL_BG, highlightbackground="#1b283d", highlightthickness=1)
        ctrl_card.pack(fill=tk.BOTH, expand=True)

        # Toggle Button: Target Mode (Desktop <-> Android)
        tk.Label(ctrl_card, text="ACTIVE TARGET MODE", font=("Segoe UI", 10, "bold"), fg=config.COLOR_TEXT_MUTED, bg=config.COLOR_PANEL_BG).pack(anchor=tk.W, padx=20, pady=(15, 2))
        
        self.toggle_btn = tk.Button(
            ctrl_card,
            textvariable=self.target_mode_var,
            font=("Segoe UI", 14, "bold"),
            fg=config.COLOR_BG,
            bg=config.COLOR_ACCENT,
            activeforeground=config.COLOR_BG,
            activebackground=config.COLOR_ACCENT_HOVER,
            bd=0,
            cursor="hand2",
            height=1,
            command=self._toggle_target_mode
        )
        self.toggle_btn.pack(fill=tk.X, padx=20, pady=(0, 15))

        # Start / Stop Action Buttons
        btn_frame = tk.Frame(ctrl_card, bg=config.COLOR_PANEL_BG)
        btn_frame.pack(fill=tk.X, padx=20, pady=(5, 15))

        self.start_btn = tk.Button(
            btn_frame,
            text="START SYSTEM",
            font=("Segoe UI", 12, "bold"),
            fg=config.COLOR_TEXT_PRIMARY,
            bg=config.COLOR_SUCCESS,
            activeforeground=config.COLOR_TEXT_PRIMARY,
            activebackground="#26af5f",
            bd=0,
            cursor="hand2",
            height=2,
            command=self.start_system
        )
        self.start_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))

        self.stop_btn = tk.Button(
            btn_frame,
            text="STOP SYSTEM",
            font=("Segoe UI", 12, "bold"),
            fg=config.COLOR_TEXT_PRIMARY,
            bg=config.COLOR_DANGER,
            activeforeground=config.COLOR_TEXT_PRIMARY,
            activebackground="#e03e4d",
            bd=0,
            cursor="hand2",
            height=2,
            state=tk.DISABLED,
            command=self.stop_system
        )
        self.stop_btn.pack(side=tk.RIGHT, fill=tk.X, expand=True)

        # --- RIGHT PANEL CONTENTS ---
        # 1. Status HUD Card
        hud_card = tk.Frame(right_frame, bg=config.COLOR_PANEL_BG, highlightbackground="#1b283d", highlightthickness=1)
        hud_card.pack(fill=tk.X, pady=(0, 15))

        # Grid system for clean HUD alignment
        for i in range(2):
            hud_card.grid_columnconfigure(i, weight=1, uniform="hud")
        
        # Row 0: Gesture Panel
        gest_frame = tk.Frame(hud_card, bg=config.COLOR_PANEL_BG, bd=0)
        gest_frame.grid(row=0, column=0, padx=20, pady=15, sticky=tk.W)
        tk.Label(gest_frame, text="LAST HAND GESTURE", font=("Segoe UI", 9, "bold"), fg=config.COLOR_TEXT_MUTED, bg=config.COLOR_PANEL_BG).pack(anchor=tk.W)
        self.lbl_gesture = tk.Label(gest_frame, textvariable=self.gesture_status_var, font=("Segoe UI", 18, "bold"), fg=config.COLOR_ACCENT, bg=config.COLOR_PANEL_BG)
        self.lbl_gesture.pack(anchor=tk.W)

        # Row 0: Voice Panel
        voice_frame = tk.Frame(hud_card, bg=config.COLOR_PANEL_BG, bd=0)
        voice_frame.grid(row=0, column=1, padx=20, pady=15, sticky=tk.W)
        tk.Label(voice_frame, text="LAST VOICE SPEECH / CMD", font=("Segoe UI", 9, "bold"), fg=config.COLOR_TEXT_MUTED, bg=config.COLOR_PANEL_BG).pack(anchor=tk.W)
        self.lbl_voice = tk.Label(voice_frame, textvariable=self.voice_status_var, font=("Segoe UI", 16, "bold"), fg=config.COLOR_ACCENT, bg=config.COLOR_PANEL_BG)
        self.lbl_voice.pack(anchor=tk.W)

        # Row 1: ADB Status Panel
        adb_frame = tk.Frame(hud_card, bg=config.COLOR_PANEL_BG, bd=0)
        adb_frame.grid(row=1, column=0, padx=20, pady=(0, 15), sticky=tk.W)
        tk.Label(adb_frame, text="ADB CONNECTION STATUS", font=("Segoe UI", 9, "bold"), fg=config.COLOR_TEXT_MUTED, bg=config.COLOR_PANEL_BG).pack(anchor=tk.W)
        self.lbl_adb = tk.Label(adb_frame, textvariable=self.adb_status_var, font=("Segoe UI", 12, "bold"), fg=config.COLOR_TEXT_PRIMARY, bg=config.COLOR_PANEL_BG)
        self.lbl_adb.pack(anchor=tk.W)

        # Row 1: Engine Diagnostics / FPS
        diag_frame = tk.Frame(hud_card, bg=config.COLOR_PANEL_BG, bd=0)
        diag_frame.grid(row=1, column=1, padx=20, pady=(0, 15), sticky=tk.W)
        tk.Label(diag_frame, text="CAMERA DIAGNOSTICS", font=("Segoe UI", 9, "bold"), fg=config.COLOR_TEXT_MUTED, bg=config.COLOR_PANEL_BG).pack(anchor=tk.W)
        self.lbl_fps = tk.Label(diag_frame, textvariable=self.fps_status_var, font=("Segoe UI", 12, "bold"), fg=config.COLOR_TEXT_PRIMARY, bg=config.COLOR_PANEL_BG)
        self.lbl_fps.pack(anchor=tk.W)

        # 2. Scrolling Logs Console Card
        logs_card = tk.Frame(right_frame, bg=config.COLOR_PANEL_BG, highlightbackground="#1b283d", highlightthickness=1)
        logs_card.pack(fill=tk.BOTH, expand=True)

        tk.Label(logs_card, text="SYSTEM EVENT LOG STREAM", font=("Segoe UI", 10, "bold"), fg=config.COLOR_TEXT_MUTED, bg=config.COLOR_PANEL_BG).pack(anchor=tk.W, padx=20, pady=(15, 5))
        
        self.logs_panel = scrolledtext.ScrolledText(
            logs_card,
            bg="#070b14",
            fg=config.COLOR_TEXT_PRIMARY,
            insertbackground=config.COLOR_ACCENT,
            font=("Consolas", 9),
            bd=0,
            highlightthickness=0,
            padx=10,
            pady=10
        )
        self.logs_panel.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 20))
        self.logs_panel.configure(state=tk.DISABLED)

    def _toggle_target_mode(self):
        """Swaps targeting command routing between Desktop and Android modes."""
        current = self.target_mode_var.get()
        new_mode = "Android" if current == "Desktop" else "Desktop"
        self.target_mode_var.set(new_mode)
        
        # Configure button graphics
        if new_mode == "Android":
            self.toggle_btn.configure(bg=config.COLOR_WARNING, activebackground="#e59400")
        else:
            self.toggle_btn.configure(bg=config.COLOR_ACCENT, activebackground=config.COLOR_ACCENT_HOVER)
        
        self.fusion.set_target_mode(new_mode)

    def start_system(self):
        """Wakes up camera capture, speech thread, and fusion dispatcher thread."""
        logger.info("Initializing NEUVEXON Engine threads...")
        self.system_running = True

        # 1. Start Multimodal Fusion
        self.fusion.start()
        self.fusion.set_target_mode(self.target_mode_var.get())

        # 2. Start Camera Capture Thread
        self.camera_thread = CameraThread(self.event_queue, self.frame_queue)
        self.camera_thread.start()

        # 3. Start Background Speech Recognition
        # Link callback to update GUI voice label immediately on speech transcribe
        self.voice.start(on_command_callback=self._update_voice_label)

        # 4. Configure Action Button States
        self.start_btn.configure(state=tk.DISABLED)
        self.stop_btn.configure(state=tk.NORMAL)
        logger.info("NEUVEXON System Online.")

    def stop_system(self):
        """Gracefully halts all child threads."""
        logger.info("Halting NEUVEXON Engine threads...")
        self.system_running = False

        # 1. Stop Camera Thread
        if self.camera_thread:
            self.camera_thread.stop()
            self.camera_thread = None

        # 2. Stop Speech Recognition
        self.voice.stop()

        # 3. Stop Fusion consumer
        self.fusion.stop()

        # 4. Configure Button States
        self.start_btn.configure(state=tk.NORMAL)
        self.stop_btn.configure(state=tk.DISABLED)

        # 5. Reset UI graphics
        self.cam_canvas.delete("all")
        self.cam_canvas.create_text(240, 180, text="System Offline", fill=config.COLOR_TEXT_MUTED, font=("Segoe UI", 16))
        self.fps_status_var.set("0.0 FPS")
        self.gesture_status_var.set("None")
        self.voice_status_var.set("None")
        
        logger.info("NEUVEXON System Offline.")

    def _update_voice_label(self, transcript):
        """Updates the speech text label instantly from the microphone thread."""
        self.root.after(0, lambda: self.voice_status_var.set(f"\"{transcript}\""))

    def _on_action_dispatched(self, source, command):
        """Callback from Fusion Engine to highlight executed commands on HUD."""
        def update_ui():
            if source == "gesture":
                # Flash gesture green/accent, set text
                self.gesture_status_var.set(command)
                logger.debug(f"GUI: Updated Gesture HUD with command '{command}'")
            elif source == "voice":
                self.voice_status_var.set(f"[{command.upper()}]")
                logger.debug(f"GUI: Updated Voice HUD with command '{command}'")
        
        self.root.after(0, update_ui)

    def _poll_logs_loop(self):
        """Retrieves and writes new log messages from the logging thread queue."""
        try:
            while True:
                # Retrieve all logs in queue (non-blocking)
                log_entry = gui_log_queue.get_nowait()
                self.logs_panel.configure(state=tk.NORMAL)
                self.logs_panel.insert(tk.END, log_entry + "\n")
                self.logs_panel.see(tk.END)
                self.logs_panel.configure(state=tk.DISABLED)
                gui_log_queue.task_done()
        except queue.Empty:
            pass

        # Loop indefinitely every 50ms
        self.root.after(50, self._poll_logs_loop)

    def _poll_frame_loop(self):
        """Renders the latest processed webcam frame from the frame queue."""
        if self.system_running:
            try:
                rgb_image, current_gesture = self.frame_queue.get_nowait()
                
                # Convert array to PhotoImage
                img = Image.fromarray(rgb_image)
                img_tk = ImageTk.PhotoImage(image=img)
                
                # Draw on Canvas
                self.cam_canvas.delete("all")
                # Keep reference to avoid garbage collection
                self.cam_canvas.image = img_tk
                self.cam_canvas.create_image(0, 0, anchor=tk.NW, image=img_tk)

                # Set diagnostic text
                if self.camera_thread:
                    self.fps_status_var.set(f"{self.camera_thread.fps:.1f} FPS")
                
                if current_gesture and current_gesture != "None":
                    self.gesture_status_var.set(current_gesture)
                
            except queue.Empty:
                pass

        # Loop indefinitely every 15ms (approx 60fps refresh limit)
        self.root.after(15, self._poll_frame_loop)

    def _check_adb_status_loop(self):
        """Periodically polls ADB device connectivity to show active plug state."""
        # Perform asynchronous status check to avoid UI freeze
        def check():
            connected = self.fusion.adb_controller.check_status()
            def update_ui():
                if connected:
                    self.adb_status_var.set("CONNECTED")
                    self.lbl_adb.configure(fg=config.COLOR_SUCCESS)
                else:
                    self.adb_status_var.set("DISCONNECTED")
                    self.lbl_adb.configure(fg=config.COLOR_DANGER)
            
            # Apply changes on Main thread
            self.root.after(0, update_ui)

        threading.Thread(target=check, daemon=True).start()
        # Poll every 5 seconds
        self.root.after(5000, self._check_adb_status_loop)

    def on_closing(self):
        """Gracefully halts threads and destroys the root Tkinter loop."""
        logger.info("Closing application window...")
        self.stop_system()
        self.root.destroy()
        logger.info("Application closed successfully.")
