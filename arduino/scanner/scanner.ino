// FoodChain kiosk: Arduino Nano runs the scanner LED, buzzer and accessibility button.
// Serial 9600 baud, one character commands from the Raspberry Pi:
//   'R'  scan screen   -> LED steady on (ready to read)
//   'S'  QR read       -> blink + "bi-bip", then LED off (report screen)
//   'E'  error         -> one long beep, LED back on
// Button press        -> Nano sends "BTN\n" (Pi starts the spoken summary)
// Power-on state is ready (LED on).

const byte LED_PIN = 3;
const byte BUZZER_PIN = 9;   // active buzzer: HIGH = sound (it has its own oscillator)
const byte BUTTON_PIN = 10;  // to GND, internal pull-up: pressed = LOW
const unsigned long DEBOUNCE_MS = 50;

bool lastStable = HIGH;
bool lastRead = HIGH;
unsigned long lastChange = 0;

void beep(unsigned int ms) {
  digitalWrite(LED_PIN, HIGH);
  digitalWrite(BUZZER_PIN, HIGH);
  delay(ms);
  digitalWrite(BUZZER_PIN, LOW);
  digitalWrite(LED_PIN, LOW);
}

void scanOk() {
  digitalWrite(LED_PIN, LOW);
  delay(80);
  beep(70);
  delay(70);
  beep(70);  // ends with LED off: report screen
}

void scanError() {
  digitalWrite(LED_PIN, LOW);
  delay(80);
  beep(400);
  digitalWrite(LED_PIN, HIGH);  // still on the scan screen
}

void setup() {
  pinMode(LED_PIN, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);
  pinMode(BUTTON_PIN, INPUT_PULLUP);
  Serial.begin(9600);
  digitalWrite(LED_PIN, HIGH);
}

void loop() {
  if (Serial.available()) {
    char c = Serial.read();
    if (c == 'R') digitalWrite(LED_PIN, HIGH);
    else if (c == 'S') scanOk();
    else if (c == 'E') scanError();
  }

  bool r = digitalRead(BUTTON_PIN);
  if (r != lastRead) {
    lastRead = r;
    lastChange = millis();
  }
  if (millis() - lastChange > DEBOUNCE_MS && r != lastStable) {
    lastStable = r;
    if (r == LOW) Serial.println("BTN");
  }
}
