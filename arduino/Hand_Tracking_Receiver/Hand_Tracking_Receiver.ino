#include <Servo.h>

// Receives target angles from hand_tracking.py over USB and moves the servos smoothly.
// Packet format: 255, then 6 angle bytes (0-180) in this order:
//   wrist, thumb rotation, thumb, index, middle, ring/pinky

const int NUM = 6;
const int pins[NUM]       = {3,   5,   6,   9,   10,  11};
const int minAngle[NUM]   = {0,   50,  0,   0,   0,   0};    // calibrated limits
const int maxAngle[NUM]   = {180, 180, 180, 180, 180, 180};
const int startAngle[NUM] = {90,  180, 180, 180, 180, 180};  // wrist centered, hand open

const int MAX_STEP = 4;              // max degrees a servo moves per update (lower = smoother/slower)
const unsigned long UPDATE_MS = 15;  // time between servo updates

Servo servos[NUM];
int current[NUM];
int target[NUM];

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(50);
  for (int i = 0; i < NUM; i++) {
    current[i] = startAngle[i];
    target[i] = startAngle[i];
    servos[i].attach(pins[i]);
    servos[i].write(current[i]);
    delay(300);  // stagger startup so the servos don't all draw power at once
  }
}

void readPackets() {
  // Read every complete packet waiting, keeping only the newest angles
  while (Serial.available() >= NUM + 1) {
    if (Serial.read() != 255) continue;  // wait for the start byte

    byte buf[NUM];
    if (Serial.readBytes(buf, NUM) < NUM) return;

    bool valid = true;
    for (int i = 0; i < NUM; i++) {
      if (buf[i] > 180) valid = false;   // out of sync, skip this packet
    }
    if (!valid) continue;

    for (int i = 0; i < NUM; i++) {
      target[i] = constrain(buf[i], minAngle[i], maxAngle[i]);
    }
  }
}

void loop() {
  readPackets();

  static unsigned long lastUpdate = 0;
  if (millis() - lastUpdate >= UPDATE_MS) {
    lastUpdate = millis();
    for (int i = 0; i < NUM; i++) {
      int step = constrain(target[i] - current[i], -MAX_STEP, MAX_STEP);
      current[i] += step;
      servos[i].write(current[i]);
    }
  }
}