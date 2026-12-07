# cv-robotic-arm
3D-printed robotic arm that mirrors your hand in real time using Python, OpenCV, and MediaPipe hand tracking, with servos driven through an Arduino.

## Hardware
- Arm design: [Humanoid Robotic Hand](https://www.thingiverse.com/thing:2269115) by grossrc on Thingiverse
- Printed on a Bambu Lab A1 (sliced in Bambu Studio), with my own tuned settings for wall count, infill, supports, and print orientation
- Servo motors controlled by an Arduino

## Code
| File | What it does |
| --- | --- |
| `hand_tracking.py` | Tracks your hand with MediaPipe, converts each finger's bend into a servo angle, and streams the angles to the Arduino over USB serial |
| `arduino/Hand_Tracking_Receiver` | Arduino sketch that reads the angle packets and moves the servos smoothly within calibrated limits |
| `arduino/Final_Movement_Test` | Preset gestures (open, fist, count, wave, wrist rotate, full demo) and single-servo control from the Serial Monitor |
| `arduino/Individual_Finger_Test` | Moves one servo at a time by typing `pin angle` in the Serial Monitor |
| `arduino/servo_test` | Tests a single servo on pin 9 |
| `hand_tracker.py` | Early test that only draws the hand landmarks |

### Wiring
| Joint | Arduino pin |
| --- | --- |
| Wrist | 3 |
| Thumb rotation (micro servo) | 5 |
| Thumb | 6 |
| Index | 9 |
| Middle | 10 |
| Ring + pinky | 11 |

The large servos are powered from an external battery pack, with its ground connected to the Arduino's GND.

### How to run
1. Upload `arduino/Hand_Tracking_Receiver` to the Arduino and close the Serial Monitor.
2. Install the Python packages: `pip install opencv-python mediapipe pyserial numpy`
3. Download the MediaPipe hand model into this folder:
   `curl -L -o hand_landmarker.task https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task`
4. Run `python hand_tracking.py` (the Arduino port is found automatically, or pass it as an argument).

Keys in the camera window: `space` pauses and opens the hand, `c` recenters the wrist, `q` quits.

## Credits
- 3D model: "Humanoid Robotic Hand" by [grossrc](https://www.thingiverse.com/thing:2269115) on Thingiverse, licensed under [Creative Commons Attribution-NonCommercial (CC BY-NC)](https://creativecommons.org/licenses/by-nc/4.0/).
- The 3D model remains under its original license; the MIT license in this repo covers the code only.
- Code written by me.
