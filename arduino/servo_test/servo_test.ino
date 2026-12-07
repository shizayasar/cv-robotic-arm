#include <Servo.h>

const int SERVO_PIN = 9;
Servo servo;

void setup() {
  Serial.begin(9600);
  servo.attach(SERVO_PIN);
  servo.write(180);                 // center position
  Serial.println("Servo at 180. Type an angle 0-180 and press Enter.");
}

void loop() {
  if (Serial.available()) {
    int angle = Serial.parseInt();
    while (Serial.available()) Serial.read();   // clear leftover newline
    if (angle >= 0 && angle <= 180) {
      servo.write(angle);
      Serial.print("Moved to ");
      Serial.println(angle);
    }
  }
}