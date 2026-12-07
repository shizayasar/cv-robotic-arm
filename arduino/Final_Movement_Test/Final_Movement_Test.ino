#include <Servo.h>

// ---------- Pins ----------
const int WRIST      = 3;
const int THUMB_ROT  = 5;   // micro servo
const int THUMB      = 6;
const int INDEX      = 9;
const int MIDDLE     = 10;
const int RING_PINKY = 11;

// ---------- Calibrated limits ----------
const int FINGER_OPEN   = 180;
const int FINGER_CLOSED = 0;
const int THUMB_DOWN    = 180;  // thumb rotation resting against palm
const int THUMB_OUT     = 50;   // thumb rotation swung out
const int WRIST_MIN     = 0;
const int WRIST_MAX     = 180;
const int WRIST_CENTER  = 90;

// ---------- Servo setup ----------
const int NUM = 6;
enum { W, TR, T, I, M, RP };   // indexes: wrist, thumb rot, thumb, index, middle, ring/pinky
const int pins[NUM] = {WRIST, THUMB_ROT, THUMB, INDEX, MIDDLE, RING_PINKY};
Servo servos[NUM];
int current[NUM] = {WRIST_CENTER, THUMB_DOWN, FINGER_OPEN, FINGER_OPEN, FINGER_OPEN, FINGER_OPEN};

// Move every servo smoothly (1 degree at a time) to its target.
// Bigger stepDelay = slower movement.
void pose(int w, int tr, int t, int i, int m, int rp, int stepDelay) {
  int target[NUM] = {w, tr, t, i, m, rp};
  bool done = false;
  while (!done) {
    done = true;
    for (int s = 0; s < NUM; s++) {
      if (current[s] < target[s]) { current[s]++; done = false; }
      else if (current[s] > target[s]) { current[s]--; done = false; }
      servos[s].write(current[s]);
    }
    delay(stepDelay);
  }
}

// ---------- Gestures ----------
void openHand() {
  // Open the fingers first (they sit on top of the thumb), then open the thumb, then swing it down
  pose(current[W], current[TR], current[T], FINGER_OPEN, FINGER_OPEN, FINGER_OPEN, 5);
  pose(current[W], current[TR], FINGER_OPEN, FINGER_OPEN, FINGER_OPEN, FINGER_OPEN, 5);
  pose(current[W], THUMB_DOWN, FINGER_OPEN, FINGER_OPEN, FINGER_OPEN, FINGER_OPEN, 5);
}

void fist() {
  // Thumb first: swing it out and curl it, then close the fingers over it
  pose(current[W], THUMB_OUT, FINGER_OPEN, FINGER_OPEN, FINGER_OPEN, FINGER_OPEN, 5);
  pose(current[W], THUMB_OUT, FINGER_CLOSED, FINGER_OPEN, FINGER_OPEN, FINGER_OPEN, 5);
  pose(current[W], THUMB_OUT, FINGER_CLOSED, FINGER_CLOSED, FINGER_CLOSED, FINGER_CLOSED, 5);
}

void countFingers() {
  fist();
  delay(600);
  pose(current[W], THUMB_OUT, FINGER_CLOSED, FINGER_OPEN, FINGER_CLOSED, FINGER_CLOSED, 5);  // 1
  delay(600);
  pose(current[W], THUMB_OUT, FINGER_CLOSED, FINGER_OPEN, FINGER_OPEN, FINGER_CLOSED, 5);    // 2
  delay(600);
  pose(current[W], THUMB_OUT, FINGER_CLOSED, FINGER_OPEN, FINGER_OPEN, FINGER_OPEN, 5);      // 3 (ring + pinky)
  delay(600);
  pose(current[W], THUMB_OUT, FINGER_OPEN, FINGER_OPEN, FINGER_OPEN, FINGER_OPEN, 5);        // 4 (thumb last)
  delay(600);
  pose(current[W], THUMB_DOWN, FINGER_OPEN, FINGER_OPEN, FINGER_OPEN, FINGER_OPEN, 5);       // thumb back down
}

void wave() {
  openHand();
  for (int n = 0; n < 3; n++) {
    pose(60,  current[TR], current[T], current[I], current[M], current[RP], 6);
    pose(120, current[TR], current[T], current[I], current[M], current[RP], 6);
  }
  pose(WRIST_CENTER, current[TR], current[T], current[I], current[M], current[RP], 6);
}

void rotateWrist() {
  pose(WRIST_MIN,    current[TR], current[T], current[I], current[M], current[RP], 10);
  delay(400);
  pose(WRIST_MAX,    current[TR], current[T], current[I], current[M], current[RP], 10);
  delay(400);
  pose(WRIST_CENTER, current[TR], current[T], current[I], current[M], current[RP], 10);
}

void fullDemo() {
  openHand();   delay(800);
  fist();       delay(800);
  openHand();   delay(800);
  countFingers(); delay(800);
  rotateWrist();  delay(800);
  wave();
  openHand();
}

// Move a single servo (by pin number) smoothly to an angle
bool moveServo(int pin, int angle) {
  for (int s = 0; s < NUM; s++) {
    if (pins[s] == pin) {
      int target[NUM];
      for (int k = 0; k < NUM; k++) target[k] = current[k];
      target[s] = angle;
      pose(target[W], target[TR], target[T], target[I], target[M], target[RP], 5);
      return true;
    }
  }
  return false;
}

void printMenu() {
  Serial.println();
  Serial.println("Single servo: type pin and angle, e.g. 9 120");
  Serial.println("  pins: 3 wrist, 5 thumb rotation, 6 thumb, 9 index, 10 middle, 11 ring/pinky");
  Serial.println("Commands:");
  Serial.println("  o = open hand");
  Serial.println("  f = fist");
  Serial.println("  c = count fingers");
  Serial.println("  w = wave");
  Serial.println("  r = rotate wrist");
  Serial.println("  d = full demo");
}

// ---------- Main ----------
void setup() {
  Serial.begin(9600);
  for (int s = 0; s < NUM; s++) {
    servos[s].attach(pins[s]);
    servos[s].write(current[s]);
    delay(300);   // stagger startup so the servos don't all draw power at once
  }
  Serial.println("Hand ready (open position).");
  printMenu();
}

void loop() {
  if (!Serial.available()) return;

  // If it starts with a number, treat it as "pin angle"
  if (isDigit(Serial.peek())) {
    int pin = Serial.parseInt();
    int angle = Serial.parseInt();
    while (Serial.available()) Serial.read();   // clear leftover newline
    if (angle < 0 || angle > 180) {
      Serial.println("Angle must be 0-180.");
    } else if (moveServo(pin, angle)) {
      Serial.print("Pin ");
      Serial.print(pin);
      Serial.print(" -> ");
      Serial.println(angle);
    } else {
      Serial.println("Unknown pin. Use 3, 5, 6, 9, 10, or 11.");
    }
    return;
  }

  // Otherwise it's a letter command
  {
    char cmd = Serial.read();
    switch (cmd) {
      case 'o': Serial.println("Opening...");        openHand();     break;
      case 'f': Serial.println("Fist...");           fist();         break;
      case 'c': Serial.println("Counting...");       countFingers(); break;
      case 'w': Serial.println("Waving...");         wave();         break;
      case 'r': Serial.println("Rotating wrist..."); rotateWrist();  break;
      case 'd': Serial.println("Full demo...");      fullDemo();     break;
      default: return;   // ignore newlines and anything else
    }
    Serial.println("Done.");
  }
}