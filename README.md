Automatic Digital Monitoring and Force Adjustment System for Femur Skeletal Traction
Academic prototype disclaimer: This project is a bench/simulation prototype for academic demonstration. It has not been validated for use on patients and must not be used to prescribe, deliver, or control clinical traction. Clinical use would require appropriate testing, ethics approval, regulatory review, and qualified clinical oversight.

1. Project Overview
This project presents a prototype system for monitoring traction force and supporting manual force adjustment in a femur skeletal traction setup. The system combines a mechanical pulley-and-rope arrangement with electronic sensing, a display, alarms, and a PC dashboard.

The traction force is adjusted manually by turning a rotating arm. A rotary encoder monitors the arm's angular position; it is not used to drive a motor or automatically adjust the traction. A load cell and HX711 module measure the load applied to the prototype. A potentiometer allows the operator to set a target threshold. The Arduino processes these inputs, displays system information on an LCD, controls indicator LEDs and a buzzer, and sends data to a Python dashboard over USB serial.
2. Project Features
- Manual force adjustment using the rotating arm and pulley mechanism.
- Load measurement using a load cell and HX711 amplifier/ADC.
- Target-threshold setting using a potentiometer.
- Rotating-arm angle measurement using a rotary encoder.
- 20 × 4 I2C LCD displaying system readings and status.
- LED indicators and buzzer for status/alarm indications.
- PC dashboard for viewing and recording measurements and status.
- Bench testing and demonstration without a patient.
3. System Architecture
Inputs: Load cell → HX711; potentiometer → target setting; rotary encoder → arm-angle measurement.

Controller: Arduino Uno reads and processes the inputs.

Outputs: LCD, three status LEDs, buzzer, and serial data sent to the PC dashboard.

Mechanical system: Frame, rotating arm, pulleys, rope and hanging test mass. Turning the arm changes the mechanical geometry and rope path, which can alter the force measured in the test setup.
4. Hardware Components
Component	Purpose
Arduino Uno	Main controller for sensor inputs, display, indicators and serial communication
Load cell	Senses the applied test load
HX711 module	Amplifies and digitizes the load-cell signal
Rotary encoder	Measures rotating-arm angle
Potentiometer	Sets the target force threshold
20 × 4 I2C LCD (address commonly 0x27)	Displays measurements, target and status
Green LED	Indicates the status assigned in the firmware
Red LED	Indicates the status assigned in the firmware
Blue LED	Indicates the status assigned in the firmware
Buzzer	Provides audible warnings according to firmware logic
Mechanical frame and shaft	Supports the pulley and rotating-arm arrangement
Pulleys and rope	Guide the rope and provide the mechanical arrangement
Hanging test mass	Applies a test load during bench testing
Jumper wires and USB cable	Electrical connections and serial communication


5. Wiring Reference
Use the pin assignments below as the reference for the firmware described in this repository. Verify the pin definitions in your actual Arduino sketch before wiring.
Arduino Uno pin	Component connection
D6	HX711 DOUT/DT
D7	HX711 SCK/CLK
D5	Rotary encoder CLK
D3	Rotary encoder DT
D4	Rotary encoder SW (push switch, if used)
D8	Buzzer
D9	Green LED (through a suitable resistor)
D10	Red LED (through a suitable resistor)
D11	Blue LED (through a suitable resistor)
A0	Potentiometer wiper/output
SDA / A4	I2C LCD SDA
SCL / A5	I2C LCD SCL
5V	Suitable module supply connections (check each module's specifications)
GND	Common ground


Wiring notes
1. Connect the load cell to the HX711 terminals according to the load-cell/HX711 markings (commonly E+, E−, A+ and A−). Wire colours vary; confirm the sensor datasheet or documentation.
2. Connect HX711 DOUT to D6 and SCK to D7.
3. Connect encoder CLK, DT and SW to D5, D3 and D4 respectively, if the encoder switch is used.
4. Connect the potentiometer's two outer terminals to the supply and ground, and the middle terminal (wiper) to A0.
5. Connect the LEDs through current-limiting resistors to their respective pins and ground, following the circuit polarity.
6. Connect the buzzer according to its type and current requirements. Use a driver if the buzzer exceeds the Arduino pin's safe current capability.
7. Connect the I2C LCD SDA to A4 and SCL to A5 on the Uno. Connect power and ground according to the module's requirements.
8. Ensure all circuit grounds are common where required.
- Arduino Implementation — Step by Step
Step 1: Install Arduino IDE
1. Download and install the Arduino IDE from the official Arduino website.
2. Connect the Arduino Uno to the computer using a USB cable.
3. Open Arduino IDE.
4. From Tools → Board, select Arduino Uno.
5. From Tools → Port, select the port assigned to your Uno (for example, COM3 on Windows, but the port may differ).
Step 2: Install libraries
In Arduino IDE, open Sketch → Include Library → Manage Libraries and install the libraries used by the sketch, such as:
- HX711 (the library version compatible with the sketch)
- LiquidCrystal_I2C
- Any other library explicitly included in the Arduino source
The rotary encoder may be handled directly by the sketch without an additional library. Check the source code for its exact dependencies.
Step 3: Open the Arduino code
1. Open DHTTester.ino file.
2. Confirm that the pin assignments match the wiring table.
3. Confirm the LCD address (commonly 0x27, but verify yours).
4. Confirm the load-cell calibration factor and calibration procedure used for your particular sensor.
5. Confirm target limits and alarm logic in the code. A software range is not a clinical prescription or a verified safety limit.
Step 4: Upload the firmware
1. Verify the circuit and ensure the prototype is unloaded as appropriate for the sketch's startup procedure.
2. Click Verify to compile.
3. Resolve any compile errors.
4. Click Upload.
5. Open Tools → Serial Monitor if the sketch uses serial diagnostics. Set the baud rate to the one defined in Serial.begin(...) in the code.
Step 5: Check the LCD and sensors
- Check that the LCD powers on and displays its startup screen.
- Confirm that the potentiometer changes the target display across the intended software range.
- With a controlled test load and appropriate precautions, confirm that the load-cell reading responds consistently.
- Turn the rotating arm in both directions and check that the encoder angle responds in both directions, as intended by the code.
- Confirm the LEDs and buzzer respond to the programmed test conditions.
Step 6: Calibrate the load cell (bench calibration only)
Calibration should be performed with known test masses, an appropriate setup, and a documented procedure. The calibration factor is specific to the load cell, mechanical mounting, electronics and firmware. Record the reference masses, displayed readings, calibration factor, procedure, and uncertainty/error. Do not treat calibration on a bench prototype as clinical validation.
8. Python Dashboard Implementation — Step by Step
The dashboard receives serial data from the Arduino and displays or records measurements. It must use the serial message format actually transmitted by the Arduino firmware.
Step 1: Install Python
1. Install a supported Python 3 version from the official Python website.
2. During Windows installation, enable the option to add Python to PATH if offered.
3. Open Command Prompt and check installation:
python --version
If your system uses the Python launcher, try:
py --version
Step 2: Prepare the dashboard folder
1. Copy or clone the repository to your computer.
2. Open Command Prompt or a terminal.
3. Navigate to the dashboard folder, for example:
cd femur-traction-monitor/Dashboard
Step 3: Install dashboard dependencies
If a requirements.txt file is provided:
python -m pip install -r requirements.txt
If the dashboard uses pyserial and tkinter, note that pyserial can be installed with:
python -m pip install pyserial
tkinter is included with many standard Windows Python installations, but may need to be installed separately on some systems.
Step 4: Identify the Arduino serial port
1. Connect the Arduino Uno.
2. In Arduino IDE, check Tools → Port.
3. Close the Arduino Serial Monitor before running the dashboard. Two programs generally cannot use the same serial port at the same time.
4. Update the dashboard's port setting (for example, COM3) to match the port assigned to your Arduino. On other operating systems, the port may look like /dev/ttyACM0 or /dev/ttyUSB0.
Step 5: Run the dashboard
From the dashboard folder, run:
python dashboard.py
If the system requires the Python launcher:
py dashboard.py
Step 6: Use the dashboard
1. Open the dashboard and select/configure the correct serial port and baud rate, if the dashboard provides these controls.
2. Connect to the Arduino.
3. Confirm that live measurements and status updates appear.
4. Check the displayed target threshold, measured load, arm angle and alarm/status indicators against the LCD and Arduino serial output.
5. Use the dashboard's logging feature, if implemented, to record bench-test data.
6. Disconnect from the serial port before closing the dashboard or reconnecting through another program.
Step 7: Verify serial format
The Python dashboard and Arduino must agree on the serial message format and baud rate. For example, if the Arduino transmits comma-separated fields, the dashboard parser must expect the same field order and separators. The example format below is illustrative only; use the actual format from your code.
measured_force,target_force,angle,status
If readings do not appear, check the baud rate, port name, serial message format, USB cable, and whether the Arduino Serial Monitor is open.
9. Testing Procedure
Perform testing on the bench or simulation only, without a patient.
Test	Procedure	Observation to record
LCD test	Power the circuit and inspect the LCD	Startup and readable display
Potentiometer test	Rotate potentiometer gradually	Target value changes as intended
Load measurement test	Apply documented known test loads	Reference load and measured reading
Encoder test	Rotate arm in both directions	Direction and measured angle
LED test	Trigger programmed status conditions	LED colour and condition
Buzzer test	Trigger programmed alarm condition	Alarm response
Dashboard test	Connect dashboard to serial port	Live data and connection state
Logging test	Run a bench-test sequence	Timestamped records, if implemented
Integrated test	Test mechanical and electronic subsystems together	Recorded readings, behaviour and observations


Record test conditions and results. Report errors, limitations and unexpected behaviour rather than assuming that a test passed.
10. Troubleshooting
Problem	Possible checks
LCD is blank	Check power, ground, I2C wiring, contrast and LCD address
HX711 not responding	Check DOUT/SCK wiring, supply, ground, library and readiness checks
Load reading is unstable	Check mounting, wiring, electrical noise, calibration and settling time
Target does not change	Check potentiometer wiring, A0 reading, code mapping and thresholds
Encoder angle is incorrect	Check CLK/DT pin mapping, wiring, decoding logic, direction and mechanical coupling
LEDs do not turn on	Check pin definitions, polarity, resistor connections and programmed conditions
Buzzer does not sound	Check buzzer type, polarity, driver and alarm logic
Dashboard cannot connect	Check port name, close Serial Monitor, verify baud rate and install pyserial
Dashboard shows no data	Check Arduino serial output, baud rate and parser field order
Port is unavailable	Disconnect/reconnect USB, check Device Manager and close other serial applications


11. Safety and Limitations
- This is an academic proof-of-concept prototype, not a medical device ready for clinical use.
- No patient testing or clinical validation is represented by this repository.
- Displayed target values, software thresholds and alarms are demonstration parameters and must not be interpreted as clinical traction prescriptions.
- The mechanical arrangement, rope, pulleys, frame, hanging mass, sensor, wiring and software require further engineering verification.
- The system does not replace the judgement, monitoring or care of qualified healthcare professionals.
- Before any proposed clinical application, the design would require a risk assessment, appropriate mechanical/electrical testing, calibration and validation, human-factors evaluation, ethics review, regulatory compliance and clinical oversight.
