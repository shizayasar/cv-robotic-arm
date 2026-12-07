"""
Webcam hand tracking -> robotic hand.

Tracks your hand with MediaPipe, converts each finger's bend into a servo angle,
and sends the angles to the Arduino running arduino/Hand_Tracking_Receiver.

Needs: opencv-python, mediapipe, pyserial, and hand_landmarker.task in this folder.
Run:   python3 hand_tracking.py              (finds the Arduino automatically)
  or:  python3 hand_tracking.py /dev/cu.usbmodem1101

Keys in the camera window:
  c      = set the current wrist roll as "center"
  space  = pause (hand returns to open) / resume
  q      = quit (opens the hand first)
"""

import math
import sys
import time

import cv2
import mediapipe as mp
import numpy as np
import serial
import serial.tools.list_ports
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

# ---------- Settings ----------
MODEL_PATH = "hand_landmarker.task"
BAUD = 115200
CAMERA_INDEX = 0
SEND_HZ = 30
SMOOTHING = 0.35  # 0 = no smoothing; closer to 1 = smoother but laggier

# ---------- Robot calibration (matches your hand) ----------
FINGER_OPEN, FINGER_CLOSED = 180, 0
THUMB_DOWN, THUMB_OUT = 180, 50
WRIST_MIN, WRIST_MAX, WRIST_CENTER = 0, 180, 90

# ---------- Tracking calibration (tune using the numbers shown on screen) ----------
CURL_OPEN_DEG = 30           # finger bend total when your finger is straight
CURL_CLOSED_DEG = 220        # finger bend total in a fist
THUMB_CURL_OPEN_DEG = 20     # thumb bend total when straight
THUMB_CURL_CLOSED_DEG = 110  # thumb bend total when curled
THUMB_ROT_FAR = 1.0          # thumb tip far from pinky knuckle -> thumb down
THUMB_ROT_NEAR = 0.55        # thumb tip close to pinky knuckle -> thumb out
WRIST_ROLL_RANGE = 70        # degrees of forearm roll mapped to the full wrist travel
INVERT_WRIST = False         # set True if the robot wrist turns the opposite way
ENABLE_WRIST = False

FINGER_CHAINS = {
    "index": [0, 5, 6, 7, 8],
    "middle": [0, 9, 10, 11, 12],
    "ring": [0, 13, 14, 15, 16],
    "pinky": [0, 17, 18, 19, 20],
}
THUMB_CHAIN = [1, 2, 3, 4]

HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17),
]

OPEN_POSE = [WRIST_CENTER, THUMB_DOWN, FINGER_OPEN, FINGER_OPEN, FINGER_OPEN, FINGER_OPEN]


# ---------- Helpers ----------
def find_port():
    if len(sys.argv) > 1:
        return sys.argv[1]
    for p in serial.tools.list_ports.comports():
        if any(tag in p.device for tag in ("usbmodem", "usbserial", "wchusbserial")):
            return p.device
    return None


def vec(a, b):
    return np.array([b.x - a.x, b.y - a.y, b.z - a.z])


def angle_between(v1, v2):
    n = np.linalg.norm(v1) * np.linalg.norm(v2)
    if n == 0:
        return 0.0
    return math.degrees(math.acos(np.clip(np.dot(v1, v2) / n, -1.0, 1.0)))


def bend_total(lm, chain):
    """Sum of the bend angles at each joint along a finger."""
    total = 0.0
    for k in range(len(chain) - 2):
        total += angle_between(vec(lm[chain[k]], lm[chain[k + 1]]),
                               vec(lm[chain[k + 1]], lm[chain[k + 2]]))
    return total


def to_unit(value, lo, hi):
    if hi == lo:
        return 0.0
    return float(np.clip((value - lo) / (hi - lo), 0.0, 1.0))


def lerp(a, b, t):
    return a + (b - a) * t


def wrist_roll(world):
    """Forearm roll from the line between the pinky and index knuckles."""
    across = vec(world[17], world[5])
    return math.degrees(math.atan2(across[2], across[0]))


def hand_to_angles(world, roll_offset):
    raw = {name: bend_total(world, chain) for name, chain in FINGER_CHAINS.items()}
    raw["thumb"] = bend_total(world, THUMB_CHAIN)

    curl = {name: to_unit(raw[name], CURL_OPEN_DEG, CURL_CLOSED_DEG) for name in FINGER_CHAINS}
    thumb_curl = to_unit(raw["thumb"], THUMB_CURL_OPEN_DEG, THUMB_CURL_CLOSED_DEG)

    palm = np.linalg.norm(vec(world[0], world[9]))
    thumb_dist = np.linalg.norm(vec(world[4], world[17])) / palm if palm else THUMB_ROT_FAR
    raw["thumb_dist"] = thumb_dist
    thumb_out = to_unit(THUMB_ROT_FAR - thumb_dist, 0.0, THUMB_ROT_FAR - THUMB_ROT_NEAR)

    wrist = WRIST_CENTER
    if ENABLE_WRIST and roll_offset is not None:
        d = (wrist_roll(world) - roll_offset + 180) % 360 - 180
        if INVERT_WRIST:
            d = -d
        t = to_unit(d, -WRIST_ROLL_RANGE, WRIST_ROLL_RANGE)
        wrist = lerp(WRIST_MIN, WRIST_MAX, t)

    angles = [
        wrist,
        lerp(THUMB_DOWN, THUMB_OUT, thumb_out),
        lerp(FINGER_OPEN, FINGER_CLOSED, thumb_curl),
        lerp(FINGER_OPEN, FINGER_CLOSED, curl["index"]),
        lerp(FINGER_OPEN, FINGER_CLOSED, curl["middle"]),
        lerp(FINGER_OPEN, FINGER_CLOSED, (curl["ring"] + curl["pinky"]) / 2),
    ]
    return angles, raw


def send(arduino, angles):
    packet = bytes([255] + [int(round(np.clip(a, 0, 180))) for a in angles])
    arduino.write(packet)


def draw_hand(frame, landmarks):
    h, w = frame.shape[:2]
    pts = [(int(p.x * w), int(p.y * h)) for p in landmarks]
    for a, b in HAND_CONNECTIONS:
        cv2.line(frame, pts[a], pts[b], (255, 180, 220), 2)
    for p in pts:
        cv2.circle(frame, p, 4, (180, 80, 255), -1)


def draw_info(frame, angles, raw, paused):
    labels = ["wrist", "thumb rot", "thumb", "index", "middle", "ring/pinky"]
    y = 25
    for label, a in zip(labels, angles):
        cv2.putText(frame, f"{label}: {int(a)}", (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)
        y += 22
    if raw:
        y += 8
        debug = (f"bend  idx {raw['index']:.0f}  mid {raw['middle']:.0f}  ring {raw['ring']:.0f}  "
                 f"pky {raw['pinky']:.0f}  thumb {raw['thumb']:.0f}  tdist {raw['thumb_dist']:.2f}")
        cv2.putText(frame, debug, (10, y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 255, 200), 1)
    status = "PAUSED (space to resume)" if paused else "LIVE  c=center wrist  space=pause  q=quit"
    cv2.putText(frame, status, (10, frame.shape[0] - 15), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 2)


# ---------- Main ----------
def main():
    port = find_port()
    if not port:
        print("Arduino not found. Plug it in and close the Serial Monitor, or pass the port:")
        print("  python3 hand_tracking.py /dev/cu.usbmodem1101")
        sys.exit(1)

    print(f"Connecting to {port}...")
    arduino = serial.Serial(port, BAUD, timeout=0)
    time.sleep(2)  # the Uno restarts when the port opens

    options = vision.HandLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=MODEL_PATH),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1,
        min_hand_detection_confidence=0.6,
        min_hand_presence_confidence=0.6,
        min_tracking_confidence=0.6,
    )
    landmarker = vision.HandLandmarker.create_from_options(options)

    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        print("Could not open the webcam. Check camera permissions for your terminal app.")
        sys.exit(1)

    smoothed = None
    raw = None
    roll_offset = None
    paused = False
    last_send = 0.0
    last_ts = -1
    start = time.monotonic()

    print("Running. Show your hand to the camera.")
    while True:
        ok, frame = cap.read()
        if not ok:
            print("Camera frame failed.")
            break
        frame = cv2.flip(frame, 1)  # mirror view so it feels natural

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        ts = max(int((time.monotonic() - start) * 1000), last_ts + 1)
        last_ts = ts
        result = landmarker.detect_for_video(mp_image, ts)

        if result.hand_landmarks:
            draw_hand(frame, result.hand_landmarks[0])
            world = result.hand_world_landmarks[0]
            if roll_offset is None:
                roll_offset = wrist_roll(world)  # first sighting becomes wrist center
            angles, raw = hand_to_angles(world, roll_offset)
            target = np.array(angles, dtype=float)
            smoothed = target if smoothed is None else smoothed * SMOOTHING + target * (1 - SMOOTHING)

        now = time.monotonic()
        if smoothed is not None and not paused and now - last_send >= 1.0 / SEND_HZ:
            send(arduino, smoothed)
            last_send = now

        draw_info(frame, smoothed if smoothed is not None else OPEN_POSE, raw, paused)
        cv2.imshow("Hand Tracking", frame)

        key = cv2.waitKey(1) & 0xFF
        if key == ord("q"):
            break
        if key == ord(" "):
            paused = not paused
            if paused:
                send(arduino, OPEN_POSE)  # return to the open position while paused
        if key == ord("c") and result.hand_landmarks:
            roll_offset = wrist_roll(result.hand_world_landmarks[0])
            print("Wrist center set.")

    print("Opening the hand and exiting...")
    send(arduino, OPEN_POSE)
    time.sleep(0.5)
    arduino.close()
    cap.release()
    landmarker.close()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
