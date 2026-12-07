# cv-robotic-arm
A 3D-printed robotic arm that mirrors your hand in real time. A webcam tracks your hand with MediaPipe, Python turns each finger's bend into a servo angle, and an Arduino drives six servos that pull the fingers through fishing-line tendons.

Built as my final project for Object Oriented Programming (CMPS 367) at the University of La Verne.

## How it works
```
Webcam → Python (OpenCV + MediaPipe) → USB serial → Arduino → Servos → Fingers
```
1. **Vision:** OpenCV captures webcam frames and MediaPipe finds 21 landmarks on the hand.
2. **Control:** For each finger, the bend angles between its joints are added up and mapped to a servo angle from 0 to 180, with smoothing so the hand doesn't jitter.
3. **Communication:** Python sends a 7-byte packet about 30 times a second: a start byte (`255`) followed by six angles, in the order wrist, thumb rotation, thumb, index, middle, ring/pinky.
4. **Hardware:** The Arduino checks each packet, clamps every angle to that joint's calibrated limits, and moves the servos a few degrees at a time so motion stays smooth.

## Hardware
- Arm design: [Humanoid Robotic Hand](https://www.thingiverse.com/thing:2269115) by grossrc on Thingiverse, built as a left hand
- Printed on a Bambu Lab A1 (sliced in Bambu Studio) in Elegoo Matte PLA (Sakura Pink), with my own tuned settings for wall count, infill, supports, and print orientation
- Elegoo UNO R3 (Arduino Uno compatible)
- 5 × MG996R servos (wrist, thumb, index, middle, ring + pinky)
- 1 × micro servo (thumb rotation)
- 4 × AA battery holder (6V) for the large servos, breadboard, and jumper wires
- 0.6 mm fishing line for the tendons and 3 mm elastic cord to spring the fingers back open
- Any webcam OpenCV can open (a laptop's built-in camera works)

### Wiring
| Joint | Arduino pin |
| --- | --- |
| Wrist | 3 |
| Thumb rotation (micro servo) | 5 |
| Thumb | 6 |
| Index | 9 |
| Middle | 10 |
| Ring + pinky | 11 |

- The five large servos take power from the battery pack through the breadboard rails.
- The micro servo is powered from the Arduino's 5V pin.
- The battery's negative rail is connected to the Arduino's GND, so all signals share a common ground.
- Plug in USB first, then connect the battery.

### Calibration
| Joint | Range |
| --- | --- |
| Fingers and thumb | 180 = open, 0 = closed |
| Thumb rotation | 180 = against the palm, 50 = swung out |
| Wrist | 0 to 180, centered at 90 |

## Code
| File | What it does |
| --- | --- |
| `hand_tracking.py` | Main program. Tracks your hand, converts finger bend into servo angles, and streams them to the Arduino |
| `arduino/Hand_Tracking_Receiver` | Arduino sketch that reads the angle packets and moves the servos smoothly within calibrated limits |
| `arduino/Final_Movement_Test` | Preset gestures (open, fist, count, wave, wrist rotate, full demo) and single-servo control from the Serial Monitor |
| `arduino/Individual_Finger_Test` | Moves one servo at a time by typing `pin angle` in the Serial Monitor |
| `arduino/servo_test` | Tests a single servo on pin 9 |
| `hand_tracker.py` | Camera-only test that draws the hand landmarks, no Arduino needed |

## How to run
1. Upload `arduino/Hand_Tracking_Receiver` to the Arduino with the Arduino IDE, then close the Serial Monitor (only one program can use the port at a time).
2. Create a Python 3.12 virtual environment and install the packages:
   ```
   pip install -r requirements.txt
   ```
3. Download the MediaPipe hand model into the project folder:
   ```
   curl -L -o hand_landmarker.task https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/latest/hand_landmarker.task
   ```
4. Run the tracker (the Arduino's port is found automatically, or you can pass it as an argument):
   ```
   python hand_tracking.py
   ```

Keys in the camera window:
| Key | Action |
| --- | --- |
| `space` | Pause tracking and open the hand, press again to resume |
| `c` | Set the current wrist angle as center |
| `q` | Open the hand and quit |

Wrist tracking is off by default (`ENABLE_WRIST = False` in `hand_tracking.py`) because the wrist moved whenever the arm was lifted.

## Troubleshooting
- **Arduino not found / resource busy:** close the Arduino IDE's Serial Monitor, or quit the IDE.
- **Camera won't open on macOS:** allow your terminal app under System Settings → Privacy & Security → Camera.
- **Thumb blocks a finger when making a fist:** the gesture sketch closes the thumb first and the fingers over it.

## Credits
- 3D model: "Humanoid Robotic Hand" by [grossrc](https://www.thingiverse.com/thing:2269115) on Thingiverse, licensed under [Creative Commons Attribution-NonCommercial (CC BY-NC)](https://creativecommons.org/licenses/by-nc/4.0/).
- The 3D model remains under its original license; the MIT license in this repo covers the code only.
- Hand tracking uses Google's [MediaPipe](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker) Hand Landmarker model.
- Code written by me.
