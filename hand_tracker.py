"""
Hand landmark viewer (no Arduino needed).

Opens the webcam and draws the 21 MediaPipe hand landmarks. Useful for checking
that the camera and hand tracking work before connecting the arm.

Needs: opencv-python, mediapipe, and hand_landmarker.task in this folder.
Press q to quit.
"""

import time

import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision

MODEL_PATH = "hand_landmarker.task"

HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17),
]

options = vision.HandLandmarkerOptions(
    base_options=mp_python.BaseOptions(model_asset_path=MODEL_PATH),
    running_mode=vision.RunningMode.VIDEO,
    num_hands=1,
)
landmarker = vision.HandLandmarker.create_from_options(options)

cap = cv2.VideoCapture(0)
print("Camera opened:", cap.isOpened())
start = time.monotonic()
last_ts = -1

while True:
    success, frame = cap.read()
    if not success:
        break

    frame = cv2.flip(frame, 1)                       # mirror the image
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)     # MediaPipe expects RGB
    image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    ts = max(int((time.monotonic() - start) * 1000), last_ts + 1)
    last_ts = ts
    result = landmarker.detect_for_video(image, ts)

    # Draw the 21 hand landmarks if a hand is found
    if result.hand_landmarks:
        h, w = frame.shape[:2]
        pts = [(int(p.x * w), int(p.y * h)) for p in result.hand_landmarks[0]]
        for a, b in HAND_CONNECTIONS:
            cv2.line(frame, pts[a], pts[b], (200, 160, 230), 2)
        for p in pts:
            cv2.circle(frame, p, 4, (150, 100, 230), -1)

    cv2.imshow("Hand Tracker", frame)
    if cv2.waitKey(1) & 0xFF == ord("q"):            # press q to quit
        break

cap.release()
landmarker.close()
cv2.destroyAllWindows()
