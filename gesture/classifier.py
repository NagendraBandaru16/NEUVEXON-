import numpy as np
import time
from collections import deque
import config
from utils.logger import logger

class GestureClassifier:
    """
    Stateful classifier to map hand landmarks to static and dynamic hand gestures.
    Static gestures: Open Palm, Closed Fist, Two Fingers Up, Two Fingers Down, Thumbs Up, Thumbs Down.
    Dynamic gestures: Swipe Left, Swipe Right.
    """
    def __init__(self):
        # Sliding window for tracking palm position over time for swipe detection
        # Stores tuples of (x, y, timestamp)
        self.palm_history = deque(maxlen=config.SWIPE_FRAME_WINDOW)
        self.last_gesture_time = 0.0
        self.last_gesture_name = "None"

    def _calculate_distance(self, p1, p2):
        """Calculate Euclidean distance between two landmarks in 3D space."""
        return np.linalg.norm(np.array([p1.x, p1.y, p1.z]) - np.array([p2.x, p2.y, p2.z]))

    def _is_finger_extended(self, landmarks, mcp_idx, pip_idx, dip_idx, tip_idx):
        """
        Determines if a finger is extended by comparing the straight-line distance
        from MCP to Tip against the cumulative segment length (MCP->PIP->DIP->Tip).
        This is rotation and scale invariant.
        """
        mcp = landmarks[mcp_idx]
        pip = landmarks[pip_idx]
        dip = landmarks[dip_idx]
        tip = landmarks[tip_idx]

        segment_sum = (self._calculate_distance(mcp, pip) +
                       self._calculate_distance(pip, dip) +
                       self._calculate_distance(dip, tip))
        straight_dist = self._calculate_distance(mcp, tip)

        if segment_sum == 0:
            return False

        # Ratio > 0.8 means the finger is straight/extended
        return (straight_dist / segment_sum) > 0.80

    def classify(self, hand_landmarks, image_width=640, image_height=480):
        """
        Classifies 21 landmarks into one of the 8 gestures.
        Applies hysteresis and swipe detection over time.
        """
        now = time.time()
        landmarks = hand_landmarks.landmark

        # Get key landmark structures
        wrist = landmarks[0]
        thumb_tip = landmarks[4]
        thumb_ip = landmarks[3]
        thumb_mcp = landmarks[2]

        # Palm center (average of all finger MCP joints)
        palm_x = np.mean([landmarks[i].x for i in [5, 9, 13, 17]])
        palm_y = np.mean([landmarks[i].y for i in [5, 9, 13, 17]])

        # Track history for Swipe detection
        self.palm_history.append((palm_x, palm_y, now))

        # Check swipe gesture if cooldown allows
        if now - self.last_gesture_time > config.GESTURE_COOLDOWN:
            swipe_gesture = self._detect_swipe()
            if swipe_gesture:
                self.last_gesture_time = now
                self.last_gesture_name = swipe_gesture
                return swipe_gesture

        # Determine states of all fingers (extended or not)
        index_up = self._is_finger_extended(landmarks, 5, 6, 7, 8)
        middle_up = self._is_finger_extended(landmarks, 9, 10, 11, 12)
        ring_up = self._is_finger_extended(landmarks, 13, 14, 15, 16)
        pinky_up = self._is_finger_extended(landmarks, 17, 18, 19, 20)

        # Thumb up: specialized horizontal/vertical check
        # For thumbs up/down, other fingers must be folded, and thumb must be straight.
        thumb_extended = self._calculate_distance(thumb_mcp, thumb_tip) > 0.85 * (
            self._calculate_distance(thumb_mcp, thumb_ip) + self._calculate_distance(thumb_ip, thumb_tip)
        )

        # Count how many of the four standard fingers are extended
        extended_count = sum([index_up, middle_up, ring_up, pinky_up])

        gesture = "None"

        # 1. Open Palm -> All four fingers extended
        if extended_count == 4:
            gesture = "Open Palm"

        # 2. Closed Fist -> All four fingers folded
        elif extended_count == 0 and not thumb_extended:
            gesture = "Closed Fist"

        # 3. Two Fingers Up or Down -> Index and Middle extended, Ring and Pinky folded
        elif index_up and middle_up and not ring_up and not pinky_up:
            # Check the vertical direction of the extended fingers
            # index tip is landmark 8, index MCP is landmark 5
            # In image coordinates, y decreases upwards.
            if landmarks[8].y < landmarks[5].y and landmarks[12].y < landmarks[9].y:
                gesture = "Two Fingers Up"
            elif landmarks[8].y > landmarks[5].y and landmarks[12].y > landmarks[9].y:
                gesture = "Two Fingers Down"

        # 4. Thumbs Up or Down -> Thumb extended, other fingers folded
        elif thumb_extended and extended_count == 0:
            # Check if thumb tip is above thumb MCP/IP
            if thumb_tip.y < thumb_mcp.y:
                gesture = "Thumbs Up"
            else:
                gesture = "Thumbs Down"

        # Apply gesture cooldown to prevent double firing of static gestures
        if gesture != "None":
            if now - self.last_gesture_time > config.GESTURE_COOLDOWN:
                self.last_gesture_time = now
                self.last_gesture_name = gesture
                return gesture
            else:
                # Return the cached gesture if within cooldown, to maintain stability
                return self.last_gesture_name

        return "None"

    def _detect_swipe(self):
        """
        Detects Swipe Left or Swipe Right using the palm coordinate history window.
        """
        if len(self.palm_history) < config.SWIPE_FRAME_WINDOW:
            return None

        first = self.palm_history[0]
        last = self.palm_history[-1]

        delta_x = last[0] - first[0]
        delta_y = last[1] - first[1]
        time_diff = last[2] - first[2]

        # Prevent divide by zero or extreme time lag
        if time_diff == 0 or time_diff > 1.5:
            return None

        # Check if X displacement is significant and Y displacement is minimal (straight horizontal line)
        if abs(delta_x) >= config.SWIPE_THRESHOLD and abs(delta_y) <= config.SWIPE_MAX_Y_TRAVEL:
            # In standard mirrored camera:
            # delta_x < 0 means movement from right to left (Swipe Left)
            # delta_x > 0 means movement from left to right (Swipe Right)
            if delta_x < -config.SWIPE_THRESHOLD:
                # Clear history to avoid re-triggering immediately
                self.palm_history.clear()
                logger.debug(f"Detected Swipe Left (dx={delta_x:.2f}, dy={delta_y:.2f})")
                return "Swipe Left"
            elif delta_x > config.SWIPE_THRESHOLD:
                self.palm_history.clear()
                logger.debug(f"Detected Swipe Right (dx={delta_x:.2f}, dy={delta_y:.2f})")
                return "Swipe Right"

        return None
