#include <Servo.h>

// Pin assignments
const int WRIST = 3;
const int THUMB_ROT = 5;   // micro servo
const int THUMB = 6;
const int INDEX = 9;
const int MIDDLE = 10;
const int RING_PINKY = 11;

const int pins[] = {WRIST, THUMB_ROT, THUMB, INDEX, MIDDLE, RING_PINKY};
const int startAngles[] = {90, 180, 180, 180, 180, 180};  // wrist centered, thumb down, fingers open
Servo servos[6];

void setup() {
  Serial.begin(9600);
  for (int i = 0; i < 6; i++) {
    servos[i].attach(pins[i]);
    servos[i].write(startAngles[i]);
    delay(300);   // stagger startup so servos don't all pull power at once
  }
  Serial.println("Ready. Type: pin angle   (example: 9 120)");
}

void loop() {
  if (Serial.available()) {
    int pin = Serial.parseInt();
    int angle = Serial.parseInt();
    while (Serial.available()) Serial.read();   // clear leftover newline

    for (int i = 0; i < 6; i++) {
      if (pins[i] == pin && angle >= 0 && angle <= 180) {
        servos[i].write(angle);
        Serial.print("Pin ");
        Serial.print(pin);
        Serial.print(" -> ");
        Serial.println(angle);
      }
    }
  }
}