#include "HX711.h"
#include <Wire.h>
#include <LiquidCrystal_I2C.h>
#include <math.h>

// =====================================================
// PIN CONNECTIONS
// =====================================================
#define HX711_DOUT 6
#define HX711_SCK  7

#define ENCODER_CLK 3
#define ENCODER_DT  2
#define ENCODER_SW  4

#define BUZZER 8

#define LED_GREEN 9
#define LED_RED   10
#define LED_BLUE  11

#define POT_PIN A0

// =====================================================
// COMPONENTS
// =====================================================
HX711 scale;
LiquidCrystal_I2C lcd(0x27, 20, 4);

// =====================================================
// CALIBRATION & SYSTEM SETTINGS
// =====================================================
// Original calibration factor was for kg (75611.11).
// Dividing by 1000.0 converts scale.get_units() output directly to grams.
const float CALIBRATION_FACTOR = 75.61111;

const float ENCODER_COUNTS_PER_REVOLUTION = 80.0;
const float ANGLE_DIRECTION = 1.0;

const float MAX_TARGET_FORCE = 100.0; // Maximum target force in grams (100 g)
const float FORCE_TOLERANCE  = 3.0;   // +/- 1.0 g tolerance window for "At Target"
const int   POT_ZERO_THRESHOLD = 15;

// =====================================================
// ENCODER VARIABLES
// =====================================================
volatile long encoderCount = 0;
volatile uint8_t previousEncoderState = 0;

const int8_t encoderTable[16] = {
   0, -1,  1,  0,
   1,  0,  0, -1,
  -1,  0,  0,  1,
   0,  1, -1,  0
};

float armAngleDegrees = 0.0;

// =====================================================
// FORCE & TIMING VARIABLES
// =====================================================
float measuredForce = 0.0; // Measured force in grams
float targetForce   = 0.0; // Target force in grams

unsigned long lastButtonTime  = 0;
unsigned long lastDisplayTime = 0;
unsigned long lastSerialTime  = 0;
unsigned long lastBuzzerTime  = 0;

const unsigned long BUTTON_DEBOUNCE  = 250;
const unsigned long DISPLAY_INTERVAL = 200;
const unsigned long SERIAL_INTERVAL  = 200;
const unsigned long ALARM_PULSE_MS   = 250;

bool buttonWasPressed = false;
bool buzzerState      = false;
int  lastSystemState  = -1;

// =====================================================
// SYSTEM STATES
// =====================================================
enum SystemState {
  STATE_IDLE,         // Target is 0 g
  STATE_BELOW_TARGET, // Pulling, below target force
  STATE_AT_TARGET,    // Within +/- tolerance of target force
  STATE_OVER_TARGET   // Exceeded target force + tolerance
};

// =====================================================
// ENCODER HELPERS & ISR
// =====================================================
inline uint8_t readEncoderState() {
  return ((uint8_t)digitalRead(ENCODER_CLK) << 1) |
         (uint8_t)digitalRead(ENCODER_DT);
}

void encoderISR() {
  uint8_t currentState = readEncoderState();
  uint8_t transition = (previousEncoderState << 2) | currentState;

  encoderCount += encoderTable[transition];
  previousEncoderState = currentState;
}

void calculateAngle() {
  noInterrupts();
  long countCopy = encoderCount;
  interrupts();

  armAngleDegrees = ANGLE_DIRECTION * ((countCopy * 360.0f) / ENCODER_COUNTS_PER_REVOLUTION);
}

void resetEncoder() {
  noInterrupts();
  encoderCount = 0;
  previousEncoderState = readEncoderState();
  interrupts();

  armAngleDegrees = 0.0;
}

void checkEncoderButton() {
  bool buttonNowPressed = (digitalRead(ENCODER_SW) == LOW);

  if (buttonNowPressed && !buttonWasPressed && (millis() - lastButtonTime >= BUTTON_DEBOUNCE)) {
    resetEncoder();
    lastButtonTime = millis();
  }

  buttonWasPressed = buttonNowPressed;
}

// =====================================================
// SENSORS
// =====================================================
void readForce() {
  if (scale.is_ready()) {
    float rawForce = scale.get_units(1);
    if (rawForce < 0.0) rawForce = 0.0;

    measuredForce = (measuredForce * 0.7f) + (rawForce * 0.3f);
  }
}

void readTargetForce() {
  long potSum = 0;
  for (int i = 0; i < 4; i++) {
    potSum += analogRead(POT_PIN);
  }
  int potAverage = potSum / 4;

  if (potAverage <= POT_ZERO_THRESHOLD) {
    targetForce = 0.0;
  } else {
    targetForce = ((potAverage - POT_ZERO_THRESHOLD) / (float)(1023 - POT_ZERO_THRESHOLD)) * MAX_TARGET_FORCE;
    if (targetForce > MAX_TARGET_FORCE) targetForce = MAX_TARGET_FORCE;
  }
}

// =====================================================
// LED & ALARM LOGIC
// =====================================================
SystemState getSystemState() {
  if (targetForce <= 0.0) {
    return STATE_IDLE;
  }
  if (measuredForce > targetForce + FORCE_TOLERANCE) {
    return STATE_OVER_TARGET;
  }
  if (fabs(measuredForce - targetForce) <= FORCE_TOLERANCE) {
    return STATE_AT_TARGET;
  }
  return STATE_BELOW_TARGET;
}

void updateSystemStatus(SystemState state) {
  switch (state) {
    case STATE_IDLE:
      digitalWrite(LED_BLUE,  LOW);
      digitalWrite(LED_GREEN, LOW);
      digitalWrite(LED_RED,   LOW);
      digitalWrite(BUZZER,    LOW);
      buzzerState = false;
      break;

    case STATE_BELOW_TARGET:
      digitalWrite(LED_BLUE,  HIGH);
      digitalWrite(LED_GREEN, LOW);
      digitalWrite(LED_RED,   LOW);
      digitalWrite(BUZZER,    HIGH);
      buzzerState = false;
      break;

    case STATE_AT_TARGET:
      digitalWrite(LED_BLUE,  LOW);
      digitalWrite(LED_GREEN, HIGH);
      digitalWrite(LED_RED,   LOW);
      digitalWrite(BUZZER,    LOW);
      buzzerState = false;
      break;

    case STATE_OVER_TARGET:
      digitalWrite(LED_BLUE,  LOW);
      digitalWrite(LED_GREEN, LOW);
      digitalWrite(LED_RED,   HIGH);

      if (millis() - lastBuzzerTime >= ALARM_PULSE_MS) {
        buzzerState = !buzzerState;
        digitalWrite(BUZZER, buzzerState ? HIGH : LOW);
        lastBuzzerTime = millis();
      }
      break;
  }
}

// =====================================================
// LCD DISPLAY
// =====================================================
void printPaddedFloat(float val, int width, int precision, const char* unit) {
  char buf[12];
  dtostrf(val, width, precision, buf);
  lcd.print(buf);
  lcd.print(unit);
}

void updateLCD(SystemState state) {
  lcd.setCursor(0, 0);
  lcd.print("Measured: ");
  printPaddedFloat(measuredForce, 5, 1, " g    ");

  lcd.setCursor(0, 1);
  lcd.print("Target:   ");
  printPaddedFloat(targetForce, 5, 1, " g    ");

  lcd.setCursor(0, 2);
  lcd.print("Angle:    ");
  printPaddedFloat(armAngleDegrees, 6, 1, "");
  lcd.print((char)223);
  lcd.print("   ");

  if (state != lastSystemState) {
    lcd.setCursor(0, 3);
    switch (state) {
      case STATE_IDLE:         lcd.print("Set target force    "); break;
      case STATE_BELOW_TARGET: lcd.print("Force below target  "); break;
      case STATE_AT_TARGET:    lcd.print("Force at target     "); break;
      case STATE_OVER_TARGET:  lcd.print("WARNING: HIGH FORCE "); break;
    }
    lastSystemState = state;
  }
}

// =====================================================
// SETUP
// =====================================================
void setup() {
  Serial.begin(115200);

  lcd.init();
  lcd.backlight();
  lcd.setCursor(0, 0);
  lcd.print("Traction Monitor");
  lcd.setCursor(0, 1);
  lcd.print("Taring scale...");

  scale.begin(HX711_DOUT, HX711_SCK);
  scale.set_scale(CALIBRATION_FACTOR);
  delay(1000);
  scale.tare();

  pinMode(ENCODER_CLK, INPUT_PULLUP);
  pinMode(ENCODER_DT, INPUT_PULLUP);
  pinMode(ENCODER_SW, INPUT_PULLUP);

  noInterrupts();
  previousEncoderState = readEncoderState();
  encoderCount = 0;
  attachInterrupt(digitalPinToInterrupt(ENCODER_CLK), encoderISR, CHANGE);
  attachInterrupt(digitalPinToInterrupt(ENCODER_DT), encoderISR, CHANGE);
  interrupts();

  pinMode(POT_PIN, INPUT);
  pinMode(LED_GREEN, OUTPUT);
  pinMode(LED_RED, OUTPUT);
  pinMode(LED_BLUE, OUTPUT);
  pinMode(BUZZER, OUTPUT);

  lcd.clear();
  Serial.println("System ready");
}

// =====================================================
// MAIN LOOP
// =====================================================
void loop() {
  calculateAngle();
  checkEncoderButton();
  readForce();
  readTargetForce();

  SystemState currentState = getSystemState();
  updateSystemStatus(currentState);

  if (millis() - lastDisplayTime >= DISPLAY_INTERVAL) {
    updateLCD(currentState);
    lastDisplayTime = millis();
  }

  if (millis() - lastSerialTime >= SERIAL_INTERVAL) {
    Serial.print("Count: ");
    Serial.print(encoderCount);
    Serial.print(" | Angle: ");
    Serial.print(armAngleDegrees, 1);
    Serial.print(" deg | Force: ");
    Serial.print(measuredForce, 1);
    Serial.print(" / ");
    Serial.print(targetForce, 1);
    Serial.println(" g");
    lastSerialTime = millis();
  }
}