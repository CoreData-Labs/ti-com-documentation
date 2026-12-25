# 📚 TI Documentation Guide

### Learn electronics. Repair what's broken. Build what's missing. 🌍⚡

Welcome! 👋 This project is a friendly, community guide to the technical documentation published by **Texas Instruments (TI)**. It explains what these documents are, why they matter, and how students, teachers, repairers, makers and AI learners can use them well.

> 📌 **Please note:** This is an independent, unofficial project. It is not affiliated with, sponsored by or endorsed by Texas Instruments. The documents belong to TI (or their respective owners). This repository is a **guide to them**, not a copy of them. Get the latest versions from [ti.com](https://www.ti.com).

---

<a id="contents"></a>

## 🧭 Table of Contents

**🚪 Start here**

1. [👋 Welcome](#welcome)
2. [🌟 Why these documents matter](#why-these-documents-matter)
3. [📄 Document types](#document-types)
4. [🧱 Product categories](#product-categories)
5. [🧱 Category deep dives](#category-deep-dives)
6. [🔎 How to read a data sheet](#how-to-read-a-data-sheet)

**🔬 Data and tools**

7. [📊 Part data at a glance](#part-data-at-a-glance)
8. [🧮 Worked examples](#worked-examples)
9. [📐 Reference tables](#reference-tables)
10. [🔗 Communication buses compared](#communication-buses-compared)
11. [🩺 Troubleshooting table](#troubleshooting-table)

**🛠 Learn and build**

12. [🪜 Learning path](#learning-path)
13. [📅 12-week study plan](#12-week-study-plan)
14. [🏫 Twelve complete lessons](#lessons)
15. [🚀 Project book](#project-book)
16. [📝 Project report template](#project-report-template)
17. [🔧 Repair handbook](#repair-handbook)
18. [🎯 Quiz](#quiz)

**🌟 Benefits**

19. [🏫 Benefits for schools](#benefits-for-schools)
20. [🎓 Benefits for colleges and universities](#benefits-for-colleges-and-universities)
21. [🧑‍💻 Benefits for self-learners](#benefits-for-self-learners)
22. [🔧 Benefits for repair](#benefits-for-repair)
23. [🚀 Benefits for new projects](#benefits-for-new-projects)
24. [🧠 Benefits for AI learning and research](#benefits-for-ai-learning-and-research)
25. [💼 Benefits for careers and income](#benefits-for-careers-and-income)
26. [🏘️ Benefits for your community](#benefits-for-your-community)
27. [🏡 Improving your daily life](#improving-your-daily-life)

**🤝 Take part**

28. [🏘️ Teacher and community kit](#teacher-and-community-kit)
29. [🧠 AI learning exercises](#ai-learning-exercises)
30. [🛟 Safety first](#safety-first)
31. [📜 Usage rights](#usage-rights)
32. [📖 Glossary](#glossary)
33. [❓ FAQ](#faq)
34. [🤝 Contributing](#contributing)
35. [🌈 A final word](#a-final-word)
36. [🚀 Step-by-Step Getting Started Guide](#step-by-step-getting-started-guide)

---

<a id="welcome"></a>

## 👋 Welcome

Electronics is all around you: in your phone charger, ceiling fan, water pump, solar light, bicycle light, television and the clinic's thermometer. Most people use these things every day without knowing how they work. When they break, they get thrown away.

Technical documentation changes that. It is how engineers tell the world exactly what a chip does, what it needs, what it can survive and how to use it. You do not need a degree to start reading it. You need curiosity, patience and a place to begin. 🌱

This guide is for:

- 🎒 School students who want to know how things work
- 🎓 College and university students in electronics, electrical, computer and mechanical fields
- 👩‍🏫 Teachers and lab instructors
- 🔧 Repair technicians and repair-shop owners
- 🤖 Makers, robotics clubs and hobbyists
- 🧠 People learning about AI and machine learning
- 🚀 Founders building products
- 🏘️ Anyone who wants to solve a local problem

[⬆️ Back to contents](#contents)

---

<a id="why-these-documents-matter"></a>

## 🌟 Why these documents matter

| Benefit                  | What it means for you                                       |
| ------------------------ | ----------------------------------------------------------- |
| 🆓 **Free to read**      | Many documents can be read without buying a textbook.       |
| 🎯 **First-hand**        | The information comes from the company that makes the part. |
| 🔢 **Real numbers**      | You see actual limits, tolerances and test conditions.      |
| 🧪 **Practical**         | Example circuits show how theory becomes hardware.          |
| 🛡️ **Safer designs**     | Maximum ratings warn you before you damage something.       |
| 💰 **Money saved**       | Choosing the right part first avoids wasted purchases.      |
| ♻️ **Less e-waste**      | Understanding a fault makes repair possible.                |
| 🌐 **A global skill**    | Engineers around the world work from documents like these.  |
| 🧠 **Better thinking**   | You practise comparing, testing and questioning claims.     |
| 🗣️ **Technical English** | You build vocabulary used in study and work.                |

[⬆️ Back to contents](#contents)

---

<a id="document-types"></a>

## 📄 Document types

Each kind of document answers a different question. Knowing which one to open saves hours. ⏱️

### 🔹 Core documents

| Document                | Question it answers                              | Best for                |
| ----------------------- | ------------------------------------------------ | ----------------------- |
| 📘 **Data sheet**       | What does this part do, and what are its limits? | Everyone                |
| 🐞 **Errata**           | What known problems does the chip have?          | Designers and debuggers |
| 📝 **Application note** | How do I solve a particular design problem?      | Students and builders   |
| 📗 **User guide**       | How do I operate this device or tool?            | Developers              |
| 🧰 **EVM User's guide** | How do I use the evaluation board?               | Labs and prototypers    |

### 🔹 Choosing and designing

| Document                 | Question it answers                           | Best for                        |
| ------------------------ | --------------------------------------------- | ------------------------------- |
| 🔍 **Selection guide**   | Which part fits my need?                      | Buyers and designers            |
| 🧩 **Solution guide**    | Which parts work together in a system?        | System planners                 |
| 🖥️ **Simulation models** | How will my circuit behave before I build it? | Students without much equipment |
| 📐 **Design files**      | How was a working board drawn and laid out?   | PCB learners                    |
| 🏗️ **Design guide**      | How was a complete reference design planned?  | Project teams                   |
| 🧾 **Test report**       | How did a design perform when measured?       | Engineers and researchers       |

### 🔹 Deeper learning

| Document                     | Question it answers                                              | Best for                 |
| ---------------------------- | ---------------------------------------------------------------- | ------------------------ |
| 📄 **White paper**           | Why does this technology or approach matter?                     | Researchers and planners |
| 📖 **E-book**                | Can I study a topic from start to finish?                        | Self-learners            |
| 📰 **Analog Design Journal** | What techniques are engineers discussing?                        | Advanced readers         |
| 🎬 **VID**                   | Which vendor item drawing applies? (defense and aerospace parts) | Specialised procurement  |
| 📚 **More literature**       | What else is available on this part?                             | Curious readers          |
| 🤝 **Third party documents** | What have other organisations published?                         | Wider research           |

### 🔹 Safety, quality and compliance

| Document                              | Question it answers                                           | Best for                        |
| ------------------------------------- | ------------------------------------------------------------- | ------------------------------- |
| 🦺 **Functional safety information**  | How can this part support a safety-related system?            | Automotive and industrial teams |
| ☢️ **Radiation & reliability report** | How does the part behave under radiation or long-term stress? | Space and high-reliability work |
| 📜 **Certificate**                    | Which standard or approval has been met?                      | Compliance teams                |

[⬆️ Back to contents](#contents)

---

<a id="product-categories"></a>

## 🧱 Product categories

Click a category to open it. Each one is a doorway into a different part of electronics. 🚪

<details>
<summary>🔊 <b>Amplifiers</b>: make small signals bigger and cleaner</summary>

**What you learn:** gain, bandwidth, noise, offset and feedback.
**Try:** a microphone preamplifier or a light-level alarm.

- Comparators
- Current-sense amplifiers: analog (with or without integrated shunt resistor) and digital power monitors (with or without integrated shunt resistor)
- Difference, fully differential and instrumentation amplifiers
- Operational amplifiers: audio, general-purpose, high-speed (GBW ≥ 50 MHz), power and precision (Vos < 1 mV)
- Programmable and variable gain amplifiers (PGAs and VGAs)
- RF amplifiers: fully differential (FDAs), gain block, low noise (LNAs) and variable gain (VGAs)
- Special function amplifiers: 4–20 mA signal conditioners, frequency converters, isolated amplifiers, line drivers, logarithmic, sample and hold, transconductance and laser drivers, transimpedance, video

</details>

<details>
<summary>🎵 <b>Audio, haptics & piezo</b>: sound, vibration and touch</summary>

**What you learn:** audio power, distortion, sampling and heat.
**Try:** a school announcement amplifier or a vibration alert for a person who is hard of hearing.

- Audio amplifiers: automotive, general-purpose, mobile and wearable, PC and notebook, speaker and TV, specialty
- Audio converters: ADCs, CODECs, DACs
- Haptics and piezo drivers, including ultrasonic cleaning ICs
- Specialty audio ICs: audio clocks, lip sync delay ICs, PWM modulators

</details>

<details>
<summary>⏰ <b>Clocks & timing</b>: the heartbeat of digital systems</summary>

**What you learn:** frequency, jitter and synchronisation.
**Try:** a school bell timer.

- Clock buffers, generators, jitter cleaners and network synchronizers
- Oscillators
- Real-time clocks (RTCs) and timers
- RF PLLs and synthesizers

</details>

<details>
<summary>📽️ <b>DLP products</b>: control light with tiny mirrors</summary>

**What you learn:** optics, projection and light control.
**Try:** study how a classroom projector forms an image.

- Automotive DMDs: exterior lighting and projection, interior display
- Display and projection DMDs: home cinema, business and education; portable; Pro-AV and large venue
- DLP controllers and drivers
- Industrial DMDs: NIR (> 700 nm), UV (< 420 nm), visible (420–700 nm)

</details>

<details>
<summary>🔄 <b>Data converters</b>: bridge the analog and digital worlds</summary>

**What you learn:** resolution, sampling rate, accuracy and reference voltage.
**Try:** a data logger for soil or water readings.

- ADCs: high-speed (≥ 10 MSPS), isolated, precision, RF receivers
- Digital potentiometers
- DACs: high-speed (> 10 MSPS), precision (≤ 10 MSPS), RF transmitters
- Integrated and special-function converters: CCD and CIS imaging AFEs, integrated precision ADCs and DACs, medical AFEs (biosensing, CT, digital X-ray, ultrasound)
- RF transceivers

</details>

<details>
<summary>🔬 <b>Die & wafer services</b>: chips before packaging</summary>

**What you learn:** how semiconductors are supplied for custom modules.
**Try:** a classroom lesson on how a wafer becomes a finished chip.

</details>

<details>
<summary>🔌 <b>Interface</b>: help devices talk to each other</summary>

**What you learn:** protocols, signal levels, noise protection and wiring.
**Try:** link sensors in two rooms using RS-485.

- CAN and LIN transceivers
- Ethernet: PHYs, retimers, redrivers and mux-buffers
- HDMI, DisplayPort and MIPI
- High-speed SerDes: FPD-Link and V3Link
- I2C, I3C and SPI: level shifters, buffers, hubs, switches, multiplexers, GPIOs
- IO-Link and digital I/O
- LVDS, M-LVDS and PECL
- Multi-switch detection (MSDI), optical networking and other interfaces
- PCIe, SAS and SATA
- RS-232, RS-485 and RS-422
- Serial digital interface (SDI) and system basis chips (SBCs)
- USB: hubs, PHYs and bridges, port protection, redrivers, USB-A, USB-C and Power Delivery controllers

</details>

<details>
<summary>🧱 <b>Isolation</b>: pass signals across a safety barrier</summary>

**What you learn:** galvanic isolation, creepage, clearance and noise immunity.
**Try:** study how a solar inverter separates high-power and control circuits.

- Digital isolators
- Isolated ADCs, amplifiers, comparators and gate drivers
- Isolated interfaces: I2C, CAN, digital inputs, LVDS, RS-485, USB
- Isolated power modules and temperature sensors
- Opto-emulators, power for signal isolators, transformer drivers
- Solid-state relays

</details>

<details>
<summary>🔢 <b>Logic & voltage translation</b>: the building blocks of digital thinking</summary>

**What you learn:** truth tables, memory, counting and voltage levels.
**Try:** a quiz buzzer that shows who pressed first.

- Buffers, drivers and transceivers (inverting, noninverting, general-purpose)
- Configurable and programmable logic, pulse and delay generators
- Flip-flops, latches and registers: counters, D-type, JK, shift registers, voltage translating
- Logic gates: AND, OR, NAND, NOR, XOR, XNOR, combination, voltage translating
- Specialty logic
- Voltage translators, level shifters and ground-level translators

</details>

<details>
<summary>💻 <b>Microcontrollers & processors</b>: the brains</summary>

**What you learn:** C programming, interrupts, timers, communication and real-time control.
**Try:** an automatic plant-watering controller.

- Automotive MCUs: body and lighting; powertrain, zonal and chassis
- General-purpose, low-power, real-time digital power, real-time motor control and sensing MCUs
- Processors and DSPs: audio and radar DSP SoCs, driver assist, automotive networking, multimedia and industrial networking

</details>

<details>
<summary>⚙️ <b>Motor drivers</b>: turn electricity into movement</summary>

**What you learn:** PWM, H-bridges, current limits and protection.
**Try:** a small line-following robot.

- Brushed DC and brushless DC (including integrated control) drivers
- Gallium nitride (GaN) motor drivers
- Half-bridge, isolated gate, low-side, optical disk, solenoid and stepper drivers

</details>

<details>
<summary>🔋 <b>Power management</b>: every project needs good power</summary>

**What you learn:** efficiency, heat, regulation, protection and battery life.
**Try:** a protected 5 V supply for a classroom kit.

- AC/DC controllers and converters
- DC/DC power modules, controllers and converters
- DDR memory power ICs and gate drivers
- High-side switches, controllers and smart eFuse switches
- Display power and drivers
- LED drivers: automotive, backlight, illumination, display, RGB
- Linear and LDO regulators, load switches, low-side switches, MOSFETs
- Multi-channel ICs (PMICs) and Power over Ethernet
- eFuses, hot-swap controllers, ideal diode and ORing controllers, power muxes
- Power stages (GaN and Si), sequencers, solid-state relays
- Supervisors, reset and watchdog ICs
- Voltage references, current references and sources

</details>

<details>
<summary>📡 <b>RF & microwave</b>: signals through the air</summary>

**What you learn:** frequency, antennas, modulation and radio noise.
**Try:** study how radar can detect presence without a camera.

- Mixers and modulators: downconverting mixers, IQ modulators and demodulators
- mmWave radar sensors: automotive and industrial
- RF amplifiers, front-end modules, PLLs, synthesizers and power detectors
- RF receivers, transmitters and transceivers

</details>

<details>
<summary>🌡️ <b>Sensors</b>: let electronics feel the world</summary>

**What you learn:** calibration, accuracy, response time and signal conditioning.
**Try:** a classroom weather station.

- Humidity sensors
- Magnetic sensors: Hall-effect current sensors, latches, switches, linear and multi-axis position
- mmWave radar sensors
- Optical sensors: light and proximity
- Specialty sensors: inductive AFEs, signal conditioners, ultrasonic AFEs
- Temperature: analog, digital and isolated sensors, switches, fan controllers, thermistors

</details>

<details>
<summary>🔀 <b>Switches & multiplexers</b>: choose which signal goes where</summary>

**What you learn:** signal routing, on-resistance and leakage.
**Try:** read eight sensors with one microcontroller input.

- Analog and precision switches and muxes
- Protocol and bus switches
- Digital multiplexers, demultiplexers, encoders and decoders

</details>

<details>
<summary>📶 <b>Wireless connectivity</b>: connect without cables</summary>

**What you learn:** range, data rate, power use and security.
**Try:** a wireless water-tank level indicator.

- Automotive wireless products
- Long-range Sub-1 GHz: transceivers, wireless MCUs and RF front ends
- Low-power 2.4 GHz products
- Wi-Fi and other wireless products

</details>

[⬆️ Back to contents](#contents)

---

<a id="category-deep-dives"></a>

## 🧱 Category deep dives

### 1. Amplifiers

**How it works:** An amplifier produces a larger or better-driven copy of a small signal. Negative feedback sets the gain of most op amp circuits.

**One idea to remember:** Non-inverting gain = 1 + Rf/Rg. A 90 kΩ and 10 kΩ pair gives a gain of 10.

**Compare when choosing:** Supply range, input and output voltage range, offset, noise, bandwidth.

**Common mistake:** Assuming the output can reach both supply rails; forgetting that higher gain leaves less bandwidth.

**Think about it:** Why does a sensor signal often need amplifying before an ADC?

### 2. Audio, haptics and piezo

**How it works:** Audio parts convert or amplify sound signals. Haptic drivers create touch feedback. Piezo parts move when voltage changes.

**One idea to remember:** Average power in a speaker = Vrms²/R. 2.83 Vrms across 8 Ω is about 1 W.

**Compare when choosing:** Output power at a stated distortion, speaker impedance, efficiency.

**Common mistake:** Reading peak power as continuous power; ignoring heat.

**Think about it:** What happens to a waveform when an amplifier clips?

### 3. Clocks and timing

**How it works:** Clocks set the pace of digital systems. Real-time clocks keep calendar time, often on a backup battery.

**One idea to remember:** An error of 20 ppm is about 1.7 seconds per day.

**Compare when choosing:** Frequency, accuracy in ppm, jitter, startup time.

**Common mistake:** Long traces to crystals; wrong load capacitors.

**Think about it:** How far could a 20 ppm clock drift in a 30-day month?

### 4. DLP products

**How it works:** A digital micromirror device holds many tiny mirrors that tilt to steer light toward or away from a lens.

**One idea to remember:** Brightness of a pixel is set by how long its mirror points toward the lens.

**Compare when choosing:** Resolution, wavelength range, controller pairing, thermal limits.

**Common mistake:** Using visible-light parts outside their wavelength range.

**Think about it:** Why does a projector need cooling?

### 5. Data converters

**How it works:** ADCs turn voltages into numbers and DACs do the reverse.

**One idea to remember:** Sample at more than twice the highest signal frequency, and filter what lies above half the sample rate.

**Compare when choosing:** Resolution, sample rate, input range, reference, noise.

**Common mistake:** Treating more bits as automatically more accurate.

**Think about it:** What is aliasing?

### 6. Die and wafer services

**How it works:** Chips are made on wafers and cut into dies. Some customers buy bare dies to build their own modules.

**One idea to remember:** Packaging protects the die and carries signals and heat.

**Compare when choosing:** Handling, storage, test coverage, assembly capability.

**Common mistake:** Treating a bare die like a packaged part.

**Think about it:** Why is a clean room needed?

### 7. Interface

**How it works:** Interface parts move data between chips, boards and machines.

**One idea to remember:** Differential signalling rejects noise that appears equally on both wires.

**Compare when choosing:** Data rate, cable length, voltage level, protection, termination.

**Common mistake:** Missing termination or a missing common reference.

**Think about it:** Why is twisted pair cable useful?

### 8. Isolation

**How it works:** Isolators pass information or power without a direct conductive path.

**One idea to remember:** Isolation can protect people and equipment and can break ground loops.

**Compare when choosing:** Working voltage, surge rating, creepage, clearance, certification.

**Common mistake:** Copper under the isolator that bridges the barrier.

**Think about it:** Why can a correct isolator still fail on a badly laid out board?

### 9. Logic and voltage translation

**How it works:** Logic parts make decisions and store bits. Translators connect parts that use different voltages.

**One idea to remember:** An input has separate thresholds for a guaranteed low and a guaranteed high.

**Compare when choosing:** Supply range, logic family, thresholds, speed, drive current.

**Common mistake:** Leaving CMOS inputs floating.

**Think about it:** Is a 3.3 V high always high enough for a 5 V input?

### 10. Microcontrollers and processors

**How it works:** A microcontroller combines a CPU, memory and peripherals. Larger processors handle heavier software.

**One idea to remember:** Interrupts let hardware ask for attention without constant checking.

**Compare when choosing:** Memory, peripherals, pins, power modes, tools.

**Common mistake:** Choosing by clock speed alone.

**Think about it:** What does a watchdog timer do?

### 11. Motor drivers

**How it works:** Drivers supply the current that a microcontroller pin cannot. An H-bridge reverses a brushed motor.

**One idea to remember:** Starting and stall current can be many times the running current.

**Compare when choosing:** Voltage, continuous and peak current, protection, heat.

**Common mistake:** Powering a motor from the logic regulator.

**Think about it:** Why do motors cause electrical noise?

### 12. Power management

**How it works:** These parts convert, protect and watch power.

**One idea to remember:** Linear regulator efficiency is roughly Vout/Vin. 3.3 V from 12 V is about 28%.

**Compare when choosing:** Input range, output current, efficiency, quiescent current, thermal limits.

**Common mistake:** Wrong capacitor type or poor layout around a switching regulator.

**Think about it:** When would you choose a switching regulator?

### 13. RF and microwave

**How it works:** Radio parts generate, amplify, mix and receive high-frequency signals.

**One idea to remember:** Wavelength = speed of light / frequency. At 2.4 GHz it is about 12.5 cm.

**Compare when choosing:** Frequency band, power, sensitivity, matching, local regulations.

**Common mistake:** Changing an antenna layout from a tested design.

**Think about it:** Why must radio products follow national rules?

### 14. Sensors

**How it works:** Sensors turn physical quantities into electrical signals.

**One idea to remember:** Accuracy is closeness to the truth; precision is repeatability.

**Compare when choosing:** Range, accuracy, resolution, response time, drift, placement.

**Common mistake:** Mounting a temperature sensor next to a hot regulator.

**Think about it:** How would you check a sensor without a laboratory?

### 15. Switches and multiplexers

**How it works:** An analog switch passes a signal when told to. A multiplexer selects one of many.

**One idea to remember:** Three select lines can choose among eight channels.

**Compare when choosing:** Signal voltage range, on-resistance, leakage, bandwidth.

**Common mistake:** Applying a signal beyond the supply range.

**Think about it:** How would you read 16 sensors with few pins?

### 16. Wireless connectivity

**How it works:** Wireless parts send data by radio.

**One idea to remember:** Lower frequencies often travel farther through obstacles, but usually need larger antennas.

**Compare when choosing:** Range, data rate, energy per message, security, certification.

**Common mistake:** Testing range only on an open desk.

**Think about it:** Which matters more for a farm sensor: speed or battery life?

[⬆️ Back to contents](#contents)

---

<a id="how-to-read-a-data-sheet"></a>

## 🔎 How to read a data sheet

You do **not** need to read every page. Follow this order:

1. **📌 First page.** Read the features, applications and description. Is this the right kind of part?
2. **🚨 Absolute maximum ratings.** Going past these can damage the part. They are not targets.
3. **✅ Recommended operating conditions.** Design inside this range.
4. **🔌 Pin functions.** Check the package too, because pin numbers can differ between packages.
5. **📊 Electrical characteristics.** Note whether a value is minimum, typical or maximum, and under what conditions.
6. **📈 Graphs.** See how behaviour changes with temperature, voltage or load.
7. **🧩 Application section.** Study the example circuit and part values.
8. **🗺️ Layout guidance.** A correct circuit can still fail on a poor board.
9. **🐞 Errata.** Check it before spending a week blaming your own code.

> 💡 **Tip:** Write a one-page summary of each part in your own words. It is one of the fastest ways to learn.

[⬆️ Back to contents](#contents)

---

<a id="part-data-at-a-glance"></a>

## 📊 Part data at a glance

Checked against TI web pages and data sheets in **December 2026**. This is a shortlist for learning, not a design reference. Values can differ by suffix and package, so confirm them in the current data sheet.

| Part                                                            | What it is                               | Supply voltage                                               | Key data                                          | Watch out for                                  |
| --------------------------------------------------------------- | ---------------------------------------- | ------------------------------------------------------------ | ------------------------------------------------- | ---------------------------------------------- |
| [TLC555](https://www.ti.com/product/TLC555)                     | CMOS timer                               | Up to 15 V; minimum 2 V, 3 V or 5 V depending on temperature | Trigger near 1/3 and threshold near 2/3 of supply | Check the output current at your voltage       |
| [LM393B](https://www.ti.com/product/lm393b)                     | Dual comparator                          | 2 V to 36 V                                                  | About 0.2 mA per channel (typical)                | Open-collector output needs a pull-up resistor |
| [SN74HC595](https://www.ti.com/product/SN74HC595)               | 8-bit shift register                     | 2 V to 6 V                                                   | 3-state outputs                                   | Limit LED current and total chip current       |
| [LM35](https://www.ti.com/product/lm35)                         | Analog temperature sensor                | 4 V to 30 V                                                  | 10 mV/°C; 0.5 °C ensured accuracy at 25 °C        | Will not meet its rating on 3.3 V              |
| [TMP117](https://www.ti.com/product/tmp117)                     | Digital temperature sensor (I2C)         | 1.7 V to 5.5 V (1.8 V minimum above 70 °C)                   | 16-bit; ±0.1 °C maximum from −20 °C to 50 °C      | Board heat affects readings                    |
| [HDC3020](https://www.ti.com/product/HDC3020)                   | Humidity and temperature sensor (I2C)    | 1.62 V to 5.5 V                                              | ±0.5 %RH typical; ±0.1 °C typical                 | "Typical" is not a guarantee                   |
| [OPT3001](https://www.ti.com/product/OPT3001)                   | Ambient light sensor (I2C)               | 1.6 V to 3.6 V                                               | 0.01 lux to 83k lux                               | Do not power it from 5 V                       |
| [INA226](https://www.ti.com/product/INA226)                     | Current, voltage and power monitor (I2C) | 2.7 V to 5.5 V                                               | Measures 0 V to 36 V bus; 16-bit                  | Never exceed 36 V on the inputs                |
| [DRV8833](https://www.ti.com/document-viewer/DRV8833/datasheet) | Dual H-bridge motor driver               | 2.7 V to 10.8 V                                              | Up to 1.5 A RMS per bridge in some packages       | PW package is rated 0.5 A RMS; heat matters    |
| [MSPM0G3507](https://www.ti.com/product/MSPM0G3507)             | Arm Cortex-M0+ microcontroller           | 1.62 V to 3.6 V                                              | Up to 80 MHz; 128 KB flash; 32 KB SRAM            | Check each pin before connecting 5 V signals   |

[⬆️ Back to contents](#contents)

---

<a id="worked-examples"></a>

## 🧮 Worked examples

These use round numbers for learning. Real parts have tolerances.

### 1. 💡 LED resistor

5 V supply, 2.0 V LED, 10 mA target:

`R = (5 − 2.0) ÷ 0.010 = 300 Ω`

Choose the standard **330 Ω**. The current becomes about **9.1 mA**.

### 2. ➗ Voltage divider

Reduce a 5 V signal for a 3.3 V input, with 10 kΩ on top and 18 kΩ to ground:

`Vout = 5 × 18 ÷ (10 + 18) = 3.21 V`

This stays below 3.3 V. Still check the input's allowed maximum, supply variation and resistor tolerance.

### 3. ⏱️ 555 blinker

RA = 10 kΩ, RB = 68 kΩ, C = 10 µF:

`f ≈ 1.44 ÷ ((RA + 2 × RB) × C) ≈ 0.99 Hz`

The output is high for about **53%** of each cycle.

### 4. 🔥 Linear regulator heat

`Power lost ≈ (Vin − Vout) × current`

| Input | Output | Current | Heat   |
| ----- | ------ | ------- | ------ |
| 5 V   | 3.3 V  | 0.2 A   | 0.34 W |
| 9 V   | 3.3 V  | 0.2 A   | 1.14 W |
| 12 V  | 3.3 V  | 0.2 A   | 1.74 W |

The same load makes much more heat from a higher input. 🌡️

### 5. 🔢 ADC step size (3.3 V reference)

| Resolution | Steps  | One step |
| ---------- | ------ | -------- |
| 8-bit      | 256    | 12.9 mV  |
| 10-bit     | 1,024  | 3.22 mV  |
| 12-bit     | 4,096  | 0.806 mV |
| 16-bit     | 65,536 | 50.4 µV  |

Resolution is not the same as accuracy. Noise, offset and the reference also matter.

### 6. 🔋 Battery life

Ideal estimate with a 2,000 mAh battery:

| Behaviour                                 | Average current | Estimated life               |
| ----------------------------------------- | --------------- | ---------------------------- |
| Always on at 5 mA                         | 5 mA            | 400 hours (about 17 days)    |
| 20 mA for 1 s each minute, 0.01 mA asleep | 0.343 mA        | 5,830 hours (about 243 days) |

Real life is shorter because of converter losses, temperature, ageing and self-discharge.

### 7. 📏 Current shunt

0.5 A through 0.1 Ω gives **50 mV** and wastes **25 mW**. The INA226 shunt input reaches about ±81.9 mV, so a 0.1 Ω shunt tops out near **0.82 A**.

[⬆️ Back to contents](#contents)

---

<a id="reference-tables"></a>

## 📐 Reference tables

### SI prefixes

| Prefix | Symbol | Multiplier     |
| ------ | ------ | -------------- |
| giga   | G      | 1,000,000,000  |
| mega   | M      | 1,000,000      |
| kilo   | k      | 1,000          |
| milli  | m      | 0.001          |
| micro  | µ      | 0.000001       |
| nano   | n      | 0.000000001    |
| pico   | p      | 0.000000000001 |

### Resistor colour code

| Colour | Digit | Multiplier     |
| ------ | ----- | -------------- |
| Black  | 0     | ×1             |
| Brown  | 1     | ×10            |
| Red    | 2     | ×100           |
| Orange | 3     | ×1,000         |
| Yellow | 4     | ×10,000        |
| Green  | 5     | ×100,000       |
| Blue   | 6     | ×1,000,000     |
| Violet | 7     | ×10,000,000    |
| Grey   | 8     | ×100,000,000   |
| White  | 9     | ×1,000,000,000 |

Tolerance bands: brown ±1%, red ±2%, gold ±5%, silver ±10%.

### E24 standard values (one decade)

1, 1.1, 1.2, 1.3, 1.5, 1.6, 1.8, 2, 2.2, 2.4, 2.7, 3, 3.3, 3.6, 3.9, 4.3, 4.7, 5.1, 5.6, 6.2, 6.8, 7.5, 8.2, 9.1

### LED resistors

The next E24 value at or above the calculated resistance, with the resulting current.

| Supply | LED voltage | Target | Resistor | Actual current | Resistor power |
| ------ | ----------- | ------ | -------- | -------------- | -------------- |
| 3.3 V  | 2 V         | 2 mA   | 680 Ω    | 1.91 mA        | 2 mW           |
| 3.3 V  | 2 V         | 5 mA   | 270 Ω    | 4.81 mA        | 6 mW           |
| 3.3 V  | 2 V         | 10 mA  | 130 Ω    | 10.00 mA       | 13 mW          |
| 3.3 V  | 2 V         | 20 mA  | 68 Ω     | 19.12 mA       | 25 mW          |
| 3.3 V  | 3 V         | 2 mA   | 150 Ω    | 2.00 mA        | 1 mW           |
| 3.3 V  | 3 V         | 5 mA   | 62 Ω     | 4.84 mA        | 1 mW           |
| 3.3 V  | 3 V         | 10 mA  | 30 Ω     | 10.00 mA       | 3 mW           |
| 3.3 V  | 3 V         | 20 mA  | 15 Ω     | 20.00 mA       | 6 mW           |
| 5 V    | 2 V         | 2 mA   | 1.5 kΩ   | 2.00 mA        | 6 mW           |
| 5 V    | 2 V         | 5 mA   | 620 Ω    | 4.84 mA        | 15 mW          |
| 5 V    | 2 V         | 10 mA  | 300 Ω    | 10.00 mA       | 30 mW          |
| 5 V    | 2 V         | 20 mA  | 150 Ω    | 20.00 mA       | 60 mW          |
| 5 V    | 3 V         | 2 mA   | 1 kΩ     | 2.00 mA        | 4 mW           |
| 5 V    | 3 V         | 5 mA   | 430 Ω    | 4.65 mA        | 9 mW           |
| 5 V    | 3 V         | 10 mA  | 200 Ω    | 10.00 mA       | 20 mW          |
| 5 V    | 3 V         | 20 mA  | 100 Ω    | 20.00 mA       | 40 mW          |
| 9 V    | 2 V         | 2 mA   | 3.6 kΩ   | 1.94 mA        | 14 mW          |
| 9 V    | 2 V         | 5 mA   | 1.5 kΩ   | 4.67 mA        | 33 mW          |
| 9 V    | 2 V         | 10 mA  | 750 Ω    | 9.33 mA        | 65 mW          |
| 9 V    | 2 V         | 20 mA  | 360 Ω    | 19.44 mA       | 136 mW         |
| 9 V    | 3 V         | 2 mA   | 3 kΩ     | 2.00 mA        | 12 mW          |
| 9 V    | 3 V         | 5 mA   | 1.2 kΩ   | 5.00 mA        | 30 mW          |
| 9 V    | 3 V         | 10 mA  | 620 Ω    | 9.68 mA        | 58 mW          |
| 9 V    | 3 V         | 20 mA  | 300 Ω    | 20.00 mA       | 120 mW         |
| 12 V   | 2 V         | 2 mA   | 5.1 kΩ   | 1.96 mA        | 20 mW          |
| 12 V   | 2 V         | 5 mA   | 2 kΩ     | 5.00 mA        | 50 mW          |
| 12 V   | 2 V         | 10 mA  | 1 kΩ     | 10.00 mA       | 100 mW         |
| 12 V   | 2 V         | 20 mA  | 510 Ω    | 19.61 mA       | 196 mW         |
| 12 V   | 3 V         | 2 mA   | 4.7 kΩ   | 1.91 mA        | 17 mW          |
| 12 V   | 3 V         | 5 mA   | 1.8 kΩ   | 5.00 mA        | 45 mW          |
| 12 V   | 3 V         | 10 mA  | 910 Ω    | 9.89 mA        | 89 mW          |
| 12 V   | 3 V         | 20 mA  | 470 Ω    | 19.15 mA       | 172 mW         |
| 24 V   | 2 V         | 2 mA   | 11 kΩ    | 2.00 mA        | 44 mW          |
| 24 V   | 2 V         | 5 mA   | 4.7 kΩ   | 4.68 mA        | 103 mW         |
| 24 V   | 2 V         | 10 mA  | 2.2 kΩ   | 10.00 mA       | 220 mW         |
| 24 V   | 2 V         | 20 mA  | 1.1 kΩ   | 20.00 mA       | 440 mW         |
| 24 V   | 3 V         | 2 mA   | 11 kΩ    | 1.91 mA        | 40 mW          |
| 24 V   | 3 V         | 5 mA   | 4.3 kΩ   | 4.88 mA        | 103 mW         |
| 24 V   | 3 V         | 10 mA  | 2.2 kΩ   | 9.55 mA        | 200 mW         |
| 24 V   | 3 V         | 20 mA  | 1.1 kΩ   | 19.09 mA       | 401 mW         |

With little voltage left over (3.3 V supply, 3.0 V LED), small variations change the current a lot.

### Voltage dividers from 5 V

| Top    | Bottom | Output |
| ------ | ------ | ------ |
| 10 kΩ  | 1 kΩ   | 0.45 V |
| 10 kΩ  | 2.2 kΩ | 0.90 V |
| 10 kΩ  | 4.7 kΩ | 1.60 V |
| 10 kΩ  | 10 kΩ  | 2.50 V |
| 10 kΩ  | 18 kΩ  | 3.21 V |
| 10 kΩ  | 20 kΩ  | 3.33 V |
| 4.7 kΩ | 10 kΩ  | 3.40 V |
| 2.2 kΩ | 10 kΩ  | 4.10 V |
| 1 kΩ   | 10 kΩ  | 4.55 V |

### RC time constants

| R      | C      | τ      | About 99% charged (5τ) |
| ------ | ------ | ------ | ---------------------- |
| 1 kΩ   | 0.1 µF | 0.1 ms | 0.5 ms                 |
| 1 kΩ   | 1 µF   | 1 ms   | 5 ms                   |
| 1 kΩ   | 10 µF  | 10 ms  | 50 ms                  |
| 1 kΩ   | 100 µF | 100 ms | 500 ms                 |
| 10 kΩ  | 0.1 µF | 1 ms   | 5 ms                   |
| 10 kΩ  | 1 µF   | 10 ms  | 50 ms                  |
| 10 kΩ  | 10 µF  | 100 ms | 500 ms                 |
| 10 kΩ  | 100 µF | 1 s    | 5 s                    |
| 100 kΩ | 0.1 µF | 10 ms  | 50 ms                  |
| 100 kΩ | 1 µF   | 100 ms | 500 ms                 |
| 100 kΩ | 10 µF  | 1 s    | 5 s                    |
| 100 kΩ | 100 µF | 10 s   | 50 s                   |
| 1 MΩ   | 0.1 µF | 100 ms | 500 ms                 |
| 1 MΩ   | 1 µF   | 1 s    | 5 s                    |
| 1 MΩ   | 10 µF  | 10 s   | 50 s                   |
| 1 MΩ   | 100 µF | 100 s  | 500 s                  |

### 555 astable frequencies (RA = 10 kΩ)

| RB     | C       | Frequency  | Duty (high) |
| ------ | ------- | ---------- | ----------- |
| 10 kΩ  | 0.01 µF | 4.8e+03 Hz | 67%         |
| 10 kΩ  | 0.1 µF  | 480 Hz     | 67%         |
| 10 kΩ  | 1 µF    | 48 Hz      | 67%         |
| 10 kΩ  | 10 µF   | 4.8 Hz     | 67%         |
| 68 kΩ  | 0.01 µF | 986 Hz     | 53%         |
| 68 kΩ  | 0.1 µF  | 98.6 Hz    | 53%         |
| 68 kΩ  | 1 µF    | 9.86 Hz    | 53%         |
| 68 kΩ  | 10 µF   | 0.986 Hz   | 53%         |
| 100 kΩ | 0.01 µF | 686 Hz     | 52%         |
| 100 kΩ | 0.1 µF  | 68.6 Hz    | 52%         |
| 100 kΩ | 1 µF    | 6.86 Hz    | 52%         |
| 100 kΩ | 10 µF   | 0.686 Hz   | 52%         |

### ADC step sizes

| Bits | 1.8 V    | 3.3 V    | 5 V      |
| ---- | -------- | -------- | -------- |
| 8    | 7.03 mV  | 12.9 mV  | 19.5 mV  |
| 10   | 1.76 mV  | 3.22 mV  | 4.88 mV  |
| 12   | 439 µV   | 806 µV   | 1.22 mV  |
| 14   | 110 µV   | 201 µV   | 305 µV   |
| 16   | 27.5 µV  | 50.4 µV  | 76.3 µV  |
| 18   | 6.87 µV  | 12.6 µV  | 19.1 µV  |
| 20   | 1.72 µV  | 3.15 µV  | 4.77 µV  |
| 24   | 0.107 µV | 0.197 µV | 0.298 µV |

### Ideal battery life (hours)

| Capacity  | 0.1 mA | 1 mA  | 10 mA | 100 mA |
| --------- | ------ | ----- | ----- | ------ |
| 220 mAh   | 2,200  | 220   | 22    | 2      |
| 800 mAh   | 8,000  | 800   | 80    | 8      |
| 1,200 mAh | 12,000 | 1,200 | 120   | 12     |
| 2,000 mAh | 20,000 | 2,000 | 200   | 20     |
| 3,000 mAh | 30,000 | 3,000 | 300   | 30     |
| 5,000 mAh | 50,000 | 5,000 | 500   | 50     |

### Linear regulator heat to 3.3 V

| Input | 50 mA  | 100 mA | 250 mA | 500 mA  |
| ----- | ------ | ------ | ------ | ------- |
| 5 V   | 0.09 W | 0.17 W | 0.43 W | 0.85 W  |
| 9 V   | 0.29 W | 0.57 W | 1.43 W | 2.85 W  |
| 12 V  | 0.43 W | 0.87 W | 2.17 W | 4.35 W  |
| 24 V  | 1.03 W | 2.07 W | 5.17 W | 10.35 W |

[⬆️ Back to contents](#contents)

---

<a id="communication-buses-compared"></a>

## 🔗 Communication buses compared

Typical textbook figures. The part's data sheet sets the real limit.

| Bus     | Signal wires                     | Typical speed                                   | Typical use                  |
| ------- | -------------------------------- | ----------------------------------------------- | ---------------------------- |
| UART    | TX, RX                           | 9.6 to 115.2 kbit/s is common                   | Debug messages, modules      |
| I2C     | SDA, SCL (with pull-ups)         | 100 kbit/s, 400 kbit/s, 1 Mbit/s                | Sensors on one board         |
| SPI     | SCK, two data lines, chip select | Often several Mbit/s or more                    | Displays, memory, converters |
| RS-485  | Differential pair                | Faster over short cables, slower over long ones | Buildings and industry       |
| CAN     | Differential pair                | Up to 1 Mbit/s (classic); CAN FD is faster      | Vehicles and machines        |
| USB 2.0 | D+, D−                           | Up to 480 Mbit/s                                | Computers and peripherals    |

All connected devices also need compatible voltage levels and a suitable ground or isolation scheme.

[⬆️ Back to contents](#contents)

---

<a id="troubleshooting-table"></a>

## 🩺 Troubleshooting table

Use only on safe, low-voltage circuits.

| Symptom                           | Check first                               | Where to read                         |
| --------------------------------- | ----------------------------------------- | ------------------------------------- |
| Nothing happens                   | Supply voltage, ground, polarity          | Recommended operating conditions      |
| Chip gets hot                     | Short circuit, overload, wrong voltage    | Absolute maximum and thermal data     |
| I2C sensor not found              | Pull-ups, address, SDA/SCL swapped        | Serial interface section              |
| Comparator output never goes high | Missing pull-up                           | Pin functions and application circuit |
| Random resets                     | Weak supply, missing capacitor, reset pin | Layout and power recommendations      |
| Noisy ADC readings                | Reference, grounding, source impedance    | Application notes                     |
| Motor driver shuts off            | Overcurrent or overheating                | Protection features                   |

[⬆️ Back to contents](#contents)

---

<a id="learning-path"></a>

## 🪜 Learning path

| Stage                | Learn                                | Make                             |
| -------------------- | ------------------------------------ | -------------------------------- |
| 🟢 **1. Basics**     | Voltage, current, resistance, safety | LED circuit                      |
| 🟢 **2. Components** | Capacitors, transistors, regulators  | Small low-voltage supply circuit |
| 🟡 **3. Signals**    | Op amps, comparators, logic          | Light or temperature alarm       |
| 🟡 **4. Code**       | C programming and microcontrollers   | Data logger                      |
| 🟠 **5. Connect**    | I2C, SPI, UART, wireless             | Remote sensor                    |
| 🔴 **6. Design**     | PCB layout, testing, documentation   | Your own product prototype       |

**Study habit:** 30 minutes a day. Read one section, try one thing, write three lines about what happened. ✍️

[⬆️ Back to contents](#contents)

---

<a id="12-week-study-plan"></a>

## 📅 12-week study plan

| Week | Topic                     | Show your result              |
| ---- | ------------------------- | ----------------------------- |
| 1    | Safety, multimeter, units | Measure three resistors       |
| 2    | Ohm's law and LEDs        | Calculate and test a resistor |
| 3    | Dividers and sensors      | Plot light against voltage    |
| 4    | Capacitors and timers     | 555 blinker                   |
| 5    | Comparators               | Night light                   |
| 6    | Logic and shift registers | 8-LED counter                 |
| 7    | Microcontroller basics    | Button and LED program        |
| 8    | ADC                       | Voltage logger                |
| 9    | I2C                       | Read a temperature sensor     |
| 10   | PWM and motors            | Speed control                 |
| 11   | Power and battery life    | Measure and compare           |
| 12   | Documentation             | Publish your project README   |

[⬆️ Back to contents](#contents)

---

<a id="lessons"></a>

## 🏫 Twelve complete lessons

### Lesson 1: Safety and measurement

**Goal:** measure voltage and resistance with a multimeter.

**Key ideas:** Voltage is measured _across_ two points. Current is measured _in series_ with the load. Resistance is measured with power off.

**Activity**

1. Measure a battery's voltage and note its label value.
2. Measure five resistors and compare each with its colour code.
3. Calculate the percentage difference: `(measured − marked) ÷ marked × 100`.

**Common mistakes:** leaving the red lead in the current socket and then measuring voltage (this shorts the supply); measuring resistance in a powered circuit.

**Check yourself**

1. Why must power be off to measure resistance? _The meter applies its own small voltage, and other voltages upset the reading._
2. A 1 kΩ resistor reads 985 Ω. What is the error? _−1.5%._

### Lesson 2: Ohm's law and power

**Goal:** use `V = I × R` and `P = V × I`.

**Activity:** put 5 V across 1 kΩ. Predict the current (5 mA) and power (25 mW), then measure.

**Stretch:** what is the smallest resistance allowed across 5 V for a 0.25 W resistor? `R = V² ÷ P = 25 ÷ 0.25 = 100 Ω`. In practice leave a margin and use a larger value or rating.

**Check yourself**

1. 12 V across 600 Ω gives what current? _20 mA._
2. How much power is that? _0.24 W, which is too close to the limit of a 0.25 W part._

### Lesson 3: LEDs and diodes

**Goal:** understand polarity and current limiting.

**Activity:** light a red LED with 330 Ω from 5 V. Reverse it and observe. Then try 1 kΩ and compare brightness.

**Key ideas:** an LED's current rises steeply with voltage, so something must limit it. The longer leg is usually the anode, but confirm in the part's data.

**Check yourself**

1. What limits current in this circuit? _The resistor._
2. With a 2.0 V LED and 1 kΩ on 5 V, what flows? _3 mA._

### Lesson 4: Voltage dividers and sensors

**Goal:** turn a changing resistance into a changing voltage.

**Activity:** connect a light-dependent resistor and 10 kΩ in series across 5 V. Record the middle voltage in bright, normal and dark conditions.

**Key ideas:** `Vout = Vin × R_bottom ÷ (R_top + R_bottom)`. A divider is for signals, not for powering loads: drawing current changes the voltage.

**Check yourself**

1. Equal resistors on 5 V give what output? _2.5 V._

### Lesson 5: Capacitors and time

**Goal:** see how a capacitor charges.

**Activity:** charge 1,000 µF through 10 kΩ and read the voltage every 5 seconds. Plot it.

**Key ideas:** the time constant is `τ = R × C = 10 s`. After one τ the capacitor reaches about 63% of the supply, and after five τ it is above 99%. Large capacitors often have wide tolerance, so your curve may differ.

**Check yourself**

1. What is τ for 100 kΩ and 10 µF? _1 s._

### Lesson 6: Transistors as switches

**Goal:** control a larger load from a small signal.

**Activity:** use a logic-level N-channel MOSFET to switch a small DC load. Add a pull-down resistor on the gate. For motors or relays, add a flyback diode across the load.

**Key ideas:** read the gate voltage at which on-resistance is specified. The threshold voltage alone does not mean the transistor is fully on.

### Lesson 7: Comparators

**Goal:** make a yes or no decision from an analog voltage.

**Activity:** build the night light in the [project guide](#project-book). Measure both comparator inputs as you cover the sensor.

**Key ideas:** an open-collector output can pull low but cannot drive high, so it needs a pull-up. Hysteresis stops flickering near the switching point.

### Lesson 8: Logic gates

**Goal:** build and test truth tables.

| A   | B   | AND | OR  | XOR | NAND |
| --- | --- | --- | --- | --- | ---- |
| 0   | 0   | 0   | 0   | 0   | 1    |
| 0   | 1   | 0   | 1   | 1   | 1    |
| 1   | 0   | 0   | 1   | 1   | 1    |
| 1   | 1   | 1   | 1   | 0   | 0    |

**Activity:** test a logic chip with switches and LEDs. Tie unused CMOS inputs to a defined level.

**Challenge:** build NOT, AND and OR using only NAND gates.

### Lesson 9: Counting in binary

**Goal:** connect numbers to hardware.

**Activity:** drive eight LEDs with a shift register and predict each pattern before running it.

| Decimal | Binary   | Hex  |
| ------- | -------- | ---- |
| 0       | 00000000 | 0x00 |
| 5       | 00000101 | 0x05 |
| 85      | 01010101 | 0x55 |
| 170     | 10101010 | 0xAA |
| 255     | 11111111 | 0xFF |

### Lesson 10: Analog to digital

**Goal:** understand resolution.

**Activity:** read a potentiometer and print both the raw number and the voltage.

**Check yourself**

1. A 10-bit converter on 5 V has what step? _About 4.9 mV._
2. Reading 512 means about what voltage? _2.5 V._

### Lesson 11: Digital buses

**Goal:** read a sensor over I2C.

**Activity:** scan for addresses, then read a temperature sensor.

**Key ideas:** both lines need pull-ups. Every device on one bus needs its own address. Many breakout boards already include pull-ups.

### Lesson 12: Documentation and presentation

**Goal:** explain your work so someone else can repeat it.

**Activity:** swap project reports with another team and try to rebuild their circuit using only their notes. Report every missing detail kindly.

### 📋 Marking rubric

| Skill       | Beginning       | Developing     | Strong                        |
| ----------- | --------------- | -------------- | ----------------------------- |
| Safety      | Needs reminders | Follows rules  | Spots risks for others        |
| Calculation | Needs help      | Mostly correct | Correct with units and checks |
| Measurement | Reads values    | Records them   | Explains differences          |
| Explanation | Describes       | Gives reasons  | Uses data sheet evidence      |

[⬆️ Back to contents](#contents)

---

<a id="project-book"></a>

## 🚀 Project book

### Project 1: One blinking LED (TLC555)

**Parts:** TLC555, 10 kΩ, 68 kΩ, 10 µF, 0.1 µF (two), 1 kΩ, LED, 5 V supply.

| Pin | Name  | Connect to                       |
| --- | ----- | -------------------------------- |
| 1   | GND   | Ground                           |
| 2   | TRIG  | Pin 6, and 10 µF to ground       |
| 3   | OUT   | 1 kΩ, then LED to ground         |
| 4   | RESET | 5 V                              |
| 5   | CONT  | 0.1 µF to ground                 |
| 6   | THRES | Pin 2                            |
| 7   | DISCH | 10 kΩ to 5 V, and 68 kΩ to pin 6 |
| 8   | VDD   | 5 V, with 0.1 µF to ground       |

**Expected:** about one blink per second.
**Experiment:** swap the capacitor for 1 µF and predict the new rate (about 10 per second).

### Project 2: Night light (LM393B)

**Parts:** LM393B, light-dependent resistor, 10 kΩ resistor, 10 kΩ potentiometer, 330 Ω, LED, 1 MΩ (optional), 0.1 µF.

| Pin     | Connect to                                                      |
| ------- | --------------------------------------------------------------- |
| 8 (VCC) | 5 V, with 0.1 µF to ground                                      |
| 4 (GND) | Ground                                                          |
| 2 (IN−) | Junction of 10 kΩ (to 5 V) and sensor (to ground)               |
| 3 (IN+) | Potentiometer wiper (ends to 5 V and ground)                    |
| 1 (OUT) | LED cathode; LED anode through 330 Ω to 5 V                     |
| 5, 6    | Unused comparator: tie one input to ground and the other to 5 V |

**How it works:** darkness raises the sensor voltage above the setting. The output pulls low and the LED lights. The 330 Ω resistor also serves as the pull-up path.
**Improve:** add 1 MΩ from output to IN+ for a little hysteresis.

### Project 3: Eight-LED counter (SN74HC595)

**Parts:** SN74HC595, eight LEDs, eight 1 kΩ resistors, 0.1 µF, Arduino-compatible 5 V board.

| Chip pin   | Connect to                       |
| ---------- | -------------------------------- |
| 14 (SER)   | Board pin 11                     |
| 11 (SRCLK) | Board pin 13                     |
| 12 (RCLK)  | Board pin 10                     |
| 13 (OE)    | Ground                           |
| 10 (SRCLR) | 5 V                              |
| 16 / 8     | 5 V / ground                     |
| 15, 1–7    | LEDs through resistors to ground |

```cpp
const int DATA = 11, CLOCK = 13, LATCH = 10;

void setup() {
  pinMode(DATA, OUTPUT);
  pinMode(CLOCK, OUTPUT);
  pinMode(LATCH, OUTPUT);
}

void loop() {
  for (int n = 0; n < 256; n++) {
    digitalWrite(LATCH, LOW);
    shiftOut(DATA, CLOCK, MSBFIRST, n);
    digitalWrite(LATCH, HIGH);
    delay(150);
  }
}
```

### Project 4: Analog thermometer (LM35)

**Wiring:** supply to 5 V, ground to ground, output to A0. Check the pin order for your package.

```cpp
void setup() { Serial.begin(9600); }

void loop() {
  int raw = analogRead(A0);
  float volts = raw * 5.0 / 1024.0;   // assumes an accurate 5 V reference
  float celsius = volts * 100.0;      // 10 mV per degree
  Serial.println(celsius);
  delay(1000);
}
```

**Think:** one ADC step is about 0.49 °C here. This basic circuit reads positive temperatures only.

### Project 5: Precise thermometer (TMP117)

**Wiring:** use a breakout board. Connect power, ground, SDA and SCL, with ADD0 to ground (address 0x48).

```cpp
#include <Wire.h>

void setup() {
  Wire.begin();
  Serial.begin(9600);
}

void loop() {
  Wire.beginTransmission(0x48);
  Wire.write(0x00);                    // temperature register
  if (Wire.endTransmission(false) == 0 && Wire.requestFrom(0x48, 2) == 2) {
    uint16_t hi = Wire.read();
    uint16_t lo = Wire.read();
    int16_t raw = (int16_t)((hi << 8) | lo);
    Serial.println(raw * 0.0078125, 3);
  } else {
    Serial.println("Sensor not found");
  }
  delay(1000);
}
```

### Project 6: Light meter (OPT3001)

⚠️ Use a **3.3 V** board, or a breakout with proper regulation and level shifting. ADDR to ground gives address 0x44.

```cpp
#include <Wire.h>

uint16_t readReg(uint8_t reg) {
  Wire.beginTransmission(0x44);
  Wire.write(reg);
  Wire.endTransmission(false);
  Wire.requestFrom(0x44, 2);
  uint16_t hi = Wire.read();
  uint16_t lo = Wire.read();
  return (hi << 8) | lo;
}

void setup() {
  Wire.begin();
  Serial.begin(9600);
  Wire.beginTransmission(0x44);
  Wire.write(0x01);                    // configuration register
  Wire.write(0xCE); Wire.write(0x10);  // auto range, continuous, 800 ms
  Wire.endTransmission();
}

void loop() {
  delay(1000);
  uint16_t r = readReg(0x00);
  float lux = 0.01 * (1UL << (r >> 12)) * (r & 0x0FFF);
  Serial.println(lux);
}
```

### Project 7: Humidity station (HDC3020)

**Wiring:** I2C as above, address pins to ground (0x44). Do not put it on the same bus address as the OPT3001: change one address.

```cpp
#include <Wire.h>

void setup() { Wire.begin(); Serial.begin(9600); }

void loop() {
  Wire.beginTransmission(0x44);
  Wire.write(0x24); Wire.write(0x00);  // single measurement
  Wire.endTransmission();
  delay(20);
  if (Wire.requestFrom(0x44, 6) == 6) {
    uint16_t t = Wire.read() << 8; t |= Wire.read(); Wire.read();  // CRC skipped
    uint16_t h = Wire.read() << 8; h |= Wire.read(); Wire.read();  // CRC skipped
    Serial.print(-45.0 + 175.0 * t / 65535.0); Serial.print(" C, ");
    Serial.print(100.0 * h / 65535.0); Serial.println(" %RH");
  }
  delay(2000);
}
```

**Extension:** add the CRC check described in the data sheet.

### Project 8: DC energy monitor (INA226)

**Use:** a low-voltage DC load only. Never connect to mains. With a 0.1 Ω shunt, keep current below about 0.8 A.

**Wiring:** shunt in series with the load; IN+ and IN− directly across the shunt; VBUS to the load supply; common ground; address 0x40 with A0 and A1 grounded.

```cpp
#include <Wire.h>

int16_t readReg(uint8_t reg) {
  Wire.beginTransmission(0x40);
  Wire.write(reg);
  Wire.endTransmission(false);
  Wire.requestFrom(0x40, 2);
  uint16_t hi = Wire.read();
  uint16_t lo = Wire.read();
  return (int16_t)((hi << 8) | lo);
}

void setup() { Wire.begin(); Serial.begin(9600); }

void loop() {
  float shunt_mV = readReg(0x01) * 0.0025;
  float bus_V    = readReg(0x02) * 0.00125;
  float amps     = (shunt_mV / 1000.0) / 0.1;
  Serial.print(bus_V); Serial.print(" V, ");
  Serial.print(amps, 3); Serial.print(" A, ");
  Serial.print(bus_V * amps, 3); Serial.println(" W");
  delay(1000);
}
```

### Project 9: Motor speed control (DRV8833)

**Wiring:** VM to a motor supply within range, grounds joined, AIN1 and AIN2 to two PWM pins, motor on AOUT1 and AOUT2, nSLEEP high. Add the capacitors the data sheet calls for. Breakout boards simplify this.

```cpp
const int IN1 = 5, IN2 = 6;
void setup() { pinMode(IN1, OUTPUT); pinMode(IN2, OUTPUT); }
void loop() {
  analogWrite(IN2, 0);   analogWrite(IN1, 150); delay(2000);  // forward
  analogWrite(IN1, 0);   delay(500);                          // coast
  analogWrite(IN2, 150); delay(2000);                         // reverse
  analogWrite(IN2, 0);   delay(500);
}
```

### Project 10: Line-following robot

Two light sensors, two motors, one driver. If the left sensor sees the line, slow the left motor; if the right sensor sees it, slow the right. **Test** with wheels off the ground first.

### Project 11: Plant watering controller

Read soil moisture, run a small low-voltage pump through a driver, and include: a maximum run time, a waiting period between waterings, a dry-tank check and a manual off switch. Keep water away from electronics.

### Project 12: Community weather station

Combine projects 5 to 7. Log time, temperature, humidity and light. Shade the sensors from direct sun, allow airflow, protect electronics from rain and compare against a trusted instrument.

### ✅ Test sheet for every project

| Check                                             | Done |
| ------------------------------------------------- | ---- |
| Supply voltage measured before inserting the chip | ☐    |
| Polarity and pin 1 checked                        | ☐    |
| Decoupling capacitor close to each chip           | ☐    |
| Nothing unexpectedly hot after one minute         | ☐    |
| Results recorded                                  | ☐    |

[⬆️ Back to contents](#contents)

---

<a id="project-report-template"></a>

## 📝 Project report template

```markdown
# Project name

## Problem

Who needs this, and why?

## Parts

Part number, package, data sheet revision.

## Circuit

Schematic and photo.

## Calculations

Show your working.

## Test results

| Test | Expected | Measured | Pass? |
| ---- | -------- | -------- | ----- |

## Safety and limits

## What I learned
```

[⬆️ Back to contents](#contents)

---

<a id="repair-handbook"></a>

## 🔧 Repair handbook

### Before you start

- Ask the owner what happened, and when.
- Check the warranty. Opening a device may end it.
- Back up or protect personal data on phones and computers.
- Photograph every step, cable position and screw.
- Agree on a cost limit and be honest if repair is not sensible.

### Toolkit

| Level        | Tools                                                                                           |
| ------------ | ----------------------------------------------------------------------------------------------- |
| Starter      | Multimeter, screwdrivers, tweezers, magnifier, labelled trays                                   |
| Intermediate | Temperature-controlled soldering iron, desoldering braid, flux, bench supply with current limit |
| Advanced     | Oscilloscope, hot-air station, microscope, thermal camera                                       |

### Testing components (power off)

| Component | Test                                         | Warning sign                                                 |
| --------- | -------------------------------------------- | ------------------------------------------------------------ |
| Fuse      | Continuity                                   | Open circuit; find out why before replacing                  |
| Resistor  | Resistance                                   | Far from marked value (parallel paths can lower the reading) |
| Diode     | Diode mode, both directions                  | Reads the same both ways                                     |
| LED       | Diode mode                                   | No faint glow (some need more voltage than the meter gives)  |
| Capacitor | Look, then capacitance meter after discharge | Bulging, leaking, shorted                                    |
| MOSFET    | Diode mode between terminals                 | Drain and source shorted both ways                           |
| Cable     | Continuity while gently bending              | Intermittent beep                                            |
| Switch    | Continuity in each position                  | No change                                                    |

### Finding the fault

1. **Reproduce** the problem.
2. **Look and smell** for burns, corrosion and cracks.
3. **Check power first:** input, protection, each regulator output.
4. **Check control signals:** enable, reset, clock.
5. **Follow the signal** from input to output, halving the search area each time.
6. **Change one thing at a time.**
7. **Confirm the cause** before replacing parts.

### Common cases

#### 🔌 Device will not turn on

Possible causes: faulty adapter, broken cable, blown protection, failed regulator, shorted capacitor, bad switch. Measure the adapter first.

#### 🔋 Does not charge

Inspect the connector for dirt and damage. Check the cable and adapter with a known good device. A swollen battery must be removed from use and handled by a qualified person.

#### 💡 LED lamp flickers

Often a supply or capacitor fault. Many lamps contain mains voltage: leave them to trained repairers.

#### 🔊 No sound

Check volume and mute settings, connectors, speaker continuity, amplifier supply and the amplifier's shutdown pin.

#### 💧 Water damage

Remove power at once. Do not charge it. Corrosion keeps working even after the device looks dry, so cleaning by a skilled repairer matters.

### Choosing a replacement part

| Compare                     | Why                                    |
| --------------------------- | -------------------------------------- |
| Full part number and suffix | Variants can differ                    |
| Package and pinout          | It must fit and connect correctly      |
| Absolute maximum ratings    | Must cover the circuit                 |
| Operating conditions        | Voltage and temperature                |
| Key performance             | Current, speed, accuracy, logic levels |
| Source                      | Counterfeit parts exist                |

### Repair record template

```markdown
Date:
Device and model:
Owner's description:
What I observed:
Measurements:
Cause:
Parts replaced:
Test after repair:
Advice to owner:
```

### Honest repair service

Quote before working, return replaced parts when asked, protect privacy, say what you could not fix, and dispose of e-waste and batteries through proper collection points.

[⬆️ Back to contents](#contents)

---

<a id="quiz"></a>

## 🎯 Quiz

Answer first, then open each answer.

**1. A 1 kΩ resistor has 5 V across it. Current?**

<details>
<summary>Show answer</summary>

5 mA

</details>

**2. What colour code is 4.7 kΩ at 5%?**

<details>
<summary>Show answer</summary>

Yellow, violet, red, gold

</details>

**3. Two 10 kΩ resistors in parallel?**

<details>
<summary>Show answer</summary>

5 kΩ

</details>

**4. Two 10 kΩ resistors in series?**

<details>
<summary>Show answer</summary>

20 kΩ

</details>

**5. Which LM393B output needs a pull-up, and why?**

<details>
<summary>Show answer</summary>

Both: they are open-collector

</details>

**6. τ for 10 kΩ and 100 µF?**

<details>
<summary>Show answer</summary>

1 s

</details>

**7. Binary for decimal 10?**

<details>
<summary>Show answer</summary>

1010

</details>

**8. Hex for 255?**

<details>
<summary>Show answer</summary>

0xFF

</details>

**9. How many steps has a 12-bit ADC?**

<details>
<summary>Show answer</summary>

4,096

</details>

**10. What does PWM change to control average power?**

<details>
<summary>Show answer</summary>

The on-time fraction (duty cycle)

</details>

**11. What do I2C lines need?**

<details>
<summary>Show answer</summary>

Pull-up resistors

</details>

**12. Which should never be exceeded: typical values or absolute maximum ratings?**

<details>
<summary>Show answer</summary>

Absolute maximum ratings

</details>

**13. Power for 12 V at 0.5 A?**

<details>
<summary>Show answer</summary>

6 W

</details>

**14. What does LDO stand for?**

<details>
<summary>Show answer</summary>

Low-dropout regulator

</details>

**15. Why add a flyback diode to a relay coil?**

<details>
<summary>Show answer</summary>

To give the coil current a safe path at switch-off

</details>

**16. What is a decoupling capacitor for?**

<details>
<summary>Show answer</summary>

Supplying brief current close to a chip and reducing supply noise

</details>

**17. Where do you look for known chip bugs?**

<details>
<summary>Show answer</summary>

Errata

</details>

**18. Can a TLC555 run from 24 V?**

<details>
<summary>Show answer</summary>

No, its maximum recommended supply is 15 V

</details>

**19. Can an OPT3001 be powered from 5 V?**

<details>
<summary>Show answer</summary>

No, its supply range is 1.6 V to 3.6 V

</details>

**20. What does isolation remove between two circuits?**

<details>
<summary>Show answer</summary>

A direct conductive path

</details>

[⬆️ Back to contents](#contents)

---

<a id="benefits-for-schools"></a>

## 🏫 Benefits for schools

### 🎒 For students

- 🔦 **Connect science to life.** Ohm's law becomes the reason an LED needs a resistor.
- 🔢 **Use maths for a purpose.** Ratios, graphs and units help you choose real components.
- 🧠 **Practise problem solving.** Guess, measure, compare and improve.
- 🗣️ **Grow technical reading skills.** Short sections make good practice.
- 🌈 **Discover careers** you may never have heard of.
- 💪 **Gain confidence** by making something that works.

### 👩‍🏫 For teachers

- 📋 **Real lesson material.** Show a real graph instead of an invented one.
- 🖥️ **Teach with limited equipment.** Simulation lets students experiment on a computer.
- 🧪 **Better lab safety.** Teach students to check ratings before applying power.
- 🧑‍🤝‍🧑 **Group work.** Give each team a different part to explain to the class.
- 📝 **Fair assessment.** Ask students to justify a design choice with evidence.

### 🗓️ Sample lesson ideas

| Lesson                 | Activity                                | Skill              |
| ---------------------- | --------------------------------------- | ------------------ |
| 💡 Light an LED        | Calculate the resistor value            | Ohm's law          |
| 🚪 Logic gates         | Build a truth table, then test it       | Logic              |
| 🌡️ Measure temperature | Compare sensor and thermometer readings | Error and accuracy |
| ⏱️ Blink a light       | Change a timer and observe              | Frequency          |
| 🔋 Battery life        | Estimate, then measure                  | Energy             |

[⬆️ Back to contents](#contents)

---

<a id="benefits-for-colleges-and-universities"></a>

## 🎓 Benefits for colleges and universities

- 📐 **Theory meets reality.** See how a real op amp differs from the ideal one in your textbook.
- 🧪 **Stronger labs.** Evaluation module guides support repeatable experiments.
- 🏗️ **Final-year projects.** Reference designs give a tested starting point that you can study and extend.
- 🖨️ **PCB design practice.** Learn grounding, decoupling and thermal layout from worked examples.
- 🔬 **Research support.** Specifications help you plan measurements and explain limitations.
- 📑 **Better reports.** Practise citing the document name, number, revision and date.
- 💼 **Interview preparation.** Be ready to explain why you chose a part.

| Field                            | Useful areas                               |
| -------------------------------- | ------------------------------------------ |
| ⚡ Electrical engineering        | Power management, isolation, motor drivers |
| 📻 Electronics and communication | Amplifiers, RF, clocks, data converters    |
| 💻 Computer engineering          | Microcontrollers, interfaces, logic        |
| 🤖 Mechatronics and robotics     | Motor drivers, sensors, control MCUs       |
| 🚗 Automotive                    | CAN, LIN, functional safety information    |
| 🩺 Biomedical                    | Medical AFEs, precision amplifiers         |
| 🌱 Agriculture and environment   | Sensors, low-power wireless                |

[⬆️ Back to contents](#contents)

---

<a id="benefits-for-self-learners"></a>

## 🧑‍💻 Benefits for self-learners

- 🕰️ **Learn at your own speed.** Reread a page as often as you like.
- 🎯 **Learn what you need.** Let a project guide your reading.
- 🌍 **Study from anywhere** with a phone or computer.
- 🏆 **Show your progress.** Publish your notes, circuits and photos.
- 🤝 **Ask better questions.** The [TI E2E support forums](https://e2e.ti.com) are easier to use when you can quote the part number, your circuit and your measurements.
- 🎥 **Go further** with TI Precision Labs training videos on ti.com.

[⬆️ Back to contents](#contents)

---

<a id="benefits-for-repair"></a>

## 🔧 Benefits for repair

Repair keeps useful things working, saves families money and reduces electronic waste. ♻️

### How documents help a repairer

- 🔍 **Identify a chip** from its markings and package information.
- 📌 **Know each pin**, so you know where to measure.
- 📏 **Know what is normal**, such as the expected output voltage.
- 🔁 **Compare replacements** by pins, ratings, package and behaviour.
- 🧯 **Find the root cause**, instead of replacing a part that will burn out again.

### A careful repair workflow

1. 👀 Look for burns, swollen capacitors, corrosion and broken joints.
2. 🔌 Disconnect power and make sure stored energy is discharged.
3. 🔎 Read the markings and find the matching data sheet.
4. 📏 With the right training, check the supply, enable, reset and output signals.
5. 🧠 Ask what could have caused the failure.
6. 🔁 Replace with a genuine, suitable part.
7. ✅ Test safely and record what you found.

> ⚠️ A data sheet describes a **chip**, not a whole appliance. For a complete product, you may also need the maker's service manual or schematic.

[⬆️ Back to contents](#contents)

---

<a id="benefits-for-new-projects"></a>

## 🚀 Benefits for new projects

Good documentation helps you go from "I wish this existed" to "I made it". ✨

### The build journey

| Step            | What to do                             | Document to open                |
| --------------- | -------------------------------------- | ------------------------------- |
| 1. 💭 Define    | Describe the problem and who has it    | Solution guide                  |
| 2. 🔍 Choose    | Compare parts                          | Selection guide, data sheet     |
| 3. 🖥️ Simulate  | Test the idea virtually                | Simulation models               |
| 4. 🧪 Prototype | Use a development or evaluation board  | EVM user's guide                |
| 5. 📐 Design    | Draw the schematic and board           | Design files, application notes |
| 6. 🐞 Debug     | Compare measurements with expectations | Errata, test report             |
| 7. 📣 Share     | Explain your work to others            | Your own README!                |

### 🧰 Helpful tools

- **TINA-TI** and **PSpice for TI** for circuit simulation
- **WEBENCH Power Designer** for power supply designs
- **Code Composer Studio** for programming TI microcontrollers and processors
- **LaunchPad** development kits for hands-on practice

### 💡 Project ideas

| Project                            | Level           | Example parts to research                                  | Who benefits          |
| ---------------------------------- | --------------- | ---------------------------------------------------------- | --------------------- |
| 💡 Blinking lamp                   | 🟢 Beginner     | TLC555                                                     | Students              |
| 🌙 Night light                     | 🟢 Beginner     | LM393B, light-dependent resistor, pull-up resistor         | Homes and streets     |
| 🔢 LED counter                     | 🟢 Beginner     | SN74HC595                                                  | Classrooms            |
| 🌡️ Room temperature monitor        | 🟢 Beginner     | TMP117 (3.3 V digital) or LM35 (needs 4 V or more)         | Schools and clinics   |
| 🚰 Water-tank alert                | 🟡 Intermediate | Comparators, Sub-1 GHz radio                               | Households            |
| 🌱 Smart irrigation                | 🟡 Intermediate | MSPM0 MCU, DRV8833 (check pump current and package rating) | Farmers and gardeners |
| ⚡ Energy monitor (low-voltage DC) | 🟡 Intermediate | INA226                                                     | Solar users           |
| 🤖 Line-following robot            | 🟡 Intermediate | DRV8833, light sensors                                     | Robotics clubs        |
| 🌦️ Village weather station         | 🔴 Advanced     | HDC3020, OPT3001, wireless MCU                             | Communities           |
| 📟 Long-range sensor network       | 🔴 Advanced     | CC1352 family                                              | Farms and campuses    |

Part numbers are starting points for research. Check availability, voltage, current and package before buying.

[⬆️ Back to contents](#contents)

---

<a id="benefits-for-ai-learning-and-research"></a>

## 🧠 Benefits for AI learning and research

Technical documentation is a rich subject for people studying AI, because it mixes text, tables, graphs, equations and diagrams.

### 🌟 What you can explore

- 📊 **Table and graph understanding:** can a system read a value _with_ its test conditions?
- 🔎 **Search and retrieval:** can it find the right section and cite it?
- ✅ **Fact checking:** can it tell "typical" from "maximum"?
- 🧮 **Engineering reasoning:** can it choose a resistor and show its working?
- 🌐 **Plain-language help:** can it explain a hard idea to a beginner?
- 🤖 **Edge AI:** run small trained models on suitable embedded hardware.

### 🚦 Important: check permission first

Being free to read does **not** mean free to use as training data. TI's [Terms of Use](https://www.ti.com/en-us/legal/terms-conditions/terms-of-use) prohibit data mining, robots and scraping on its services, and limit how content may be copied and shared.

- ❌ Do not scrape ti.com or bulk-download documents.
- ❌ Do not publish TI documents as a training dataset.
- ✅ Get written permission from TI before using its documents to train, fine-tune or build a searchable AI knowledge base.
- ✅ For experiments, use material you wrote yourself or material licensed for AI training.

### 🤝 Using AI as a study partner

- Ask it to explain a term, then **verify** the answer in the official document.
- Never trust an AI-generated pin number, voltage limit or part replacement without checking.

[⬆️ Back to contents](#contents)

---

<a id="benefits-for-careers-and-income"></a>

## 💼 Benefits for careers and income

Skills built with documentation can support many paths:

- 🔧 Repair technician or repair-shop owner
- 🛠️ Electronics or maintenance technician
- 🖥️ Embedded software developer
- 📐 PCB designer
- 🧪 Test engineer
- ☀️ Solar and power systems work (with the required training and licence)
- 👩‍🏫 Instructor or workshop leader
- ✍️ Technical writer or translator
- 🚀 Hardware entrepreneur

Documentation alone does not make you qualified. Combine it with practice, mentoring and recognised training. 🌱

[⬆️ Back to contents](#contents)

---

<a id="benefits-for-your-community"></a>

## 🏘️ Benefits for your community

- ♻️ **Less waste:** more devices repaired, fewer thrown away.
- 💰 **Money stays local:** neighbours can pay a local repairer.
- 🚰 **Local solutions:** water alerts, irrigation and lighting suited to local needs.
- 👩‍🔬 **More inclusion:** welcome girls, boys and adults into technology.
- 🧑‍🏫 **Shared knowledge:** one learner can teach ten more.
- 🦻 **Accessibility:** build visual or vibration alerts for people who need them.

### 🎉 Start something small

1. 📅 Hold a weekly electronics circle at a school or library.
2. 🧰 Collect a shared toolkit.
3. 🔧 Organise a repair day for safe, low-voltage items.
4. 🌐 Explain one document each month in your local language, **in your own words**.
5. 🏆 Hold a project fair where everyone shows what they tried, including what failed.

[⬆️ Back to contents](#contents)

---

<a id="improving-your-daily-life"></a>

## 🏡 Improving your daily life

| Everyday question                     | What you can learn                |
| ------------------------------------- | --------------------------------- |
| 🔌 Why does my charger get hot?       | Efficiency and heat               |
| 🔋 Why does my battery drain quickly? | Current use and sleep modes       |
| 💡 Why does an LED bulb flicker?      | LED drivers and power quality     |
| 🔊 Why does my speaker distort?       | Amplifier limits and clipping     |
| 📶 Why is the wireless range poor?    | Frequency, antennas and obstacles |

You also gain habits that help far beyond electronics: reading carefully, checking claims, keeping notes and asking for evidence. 🧠

[⬆️ Back to contents](#contents)

---

<a id="teacher-and-community-kit"></a>

## 🏘️ Teacher and community kit

### Starting an electronics club

1. Find one adult lead and one helper.
2. Pick a safe room with a first-aid kit.
3. Agree on rules: low voltage only, eye protection when soldering or cutting, no food on benches.
4. Start with six to twelve learners in pairs.
5. Meet weekly and finish each session by sharing one thing learned.

### Shared kit for one pair

Breadboard, jumper wires, multimeter, 5 V supply with protection, resistor set, capacitors, LEDs, push buttons, potentiometer, a few logic chips and one microcontroller board. Add sensors as the group grows. Label boxes and count parts together.

### Session plan (90 minutes)

| Minutes | Activity                                          |
| ------- | ------------------------------------------------- |
| 0–10    | Safety reminder and a question to spark curiosity |
| 10–25   | Short demonstration                               |
| 25–70   | Build and measure in pairs                        |
| 70–80   | Share results, including failures                 |
| 80–90   | Tidy and write notes                              |

### Funding ideas

Ask local schools, libraries, businesses and parents. Offer a public demonstration. Share equipment between groups. Publish a simple list of what money bought.

### Repair day

- Accept only safe, low-voltage items. Refuse swollen batteries and mains appliances unless a qualified person is present.
- Use an intake form and tell owners that repair is not guaranteed.
- Remove or protect personal data.
- Record fixed, not fixed and referred items, and learn from the totals.

### Including everyone

Rotate roles (builder, measurer, recorder, presenter). Provide large-print sheets. Use colour plus labels, since some learners cannot tell certain colours apart. Explain terms in the local language. Make sure quiet learners get the tools too.

### Impact log

| Month | Learners | Sessions | Items repaired | Projects finished |
| ----- | -------- | -------- | -------------- | ----------------- |
|       |          |          |                |                   |

[⬆️ Back to contents](#contents)

---

<a id="ai-learning-exercises"></a>

## 🧠 AI learning exercises

### Exercise 1: Make a small question set

Measure your own circuits and write records:

```json
{"setup": "5 V supply, 330 ohm resistor, red LED",
 "question": "Estimate the LED current",
 "answer": "About 9 mA, assuming 2.0 V across the LED",
 "source": "my own measurement"}
```

### Exercise 2: Fit a sensor model

Record your light sensor readings next to a reference meter. Split the data into training and test sets. Fit a line or curve and report the error on the test set only.

### Exercise 3: Classify motor states

Log your own current readings for _free running_, _loaded_ and _off_. Start with simple thresholds, then compare a small decision tree. If thresholds work as well, keep them.

### Exercise 4: Evaluate an AI helper

Ask it ten electronics questions and check every answer by calculation or a current official document.

| Question | AI answer | Verified answer | Correct? | Note |
| -------- | --------- | --------------- | -------- | ---- |
|          |           |                 |          |      |

### Good practice

- Record where every item came from.
- Keep personal information out.
- Report failures, not only successes.
- Never let a model control safety-related hardware without independent limits.

### Questions to discuss

1. Why is a confident wrong voltage more risky than "I don't know"?
2. What does a model miss if a table loses its footnotes?
3. When is a simple rule better than machine learning?

[⬆️ Back to contents](#contents)

---

<a id="safety-first"></a>

## 🛟 Safety first

- ⚡ **Mains electricity can kill.** Beginners should work only with low-voltage circuits. Leave mains repairs to trained people.
- 🔋 **Batteries can catch fire.** Never short, puncture or charge them incorrectly.
- 🔌 **Capacitors can hold charge** after power is removed.
- 🔥 **Soldering needs care:** use a stand, ventilation and eye protection.
- 🩺 **Do not build life-critical medical devices** from hobby projects.
- 👨‍👩‍👧 **Young learners** need adult supervision.

[⬆️ Back to contents](#contents)

---

<a id="usage-rights"></a>

## 📜 Usage rights

This summary is not legal advice. Read the current [TI Terms of Use](https://www.ti.com/en-us/legal/terms-conditions/terms-of-use) and any notice inside each document, software package or design file.

At the time of writing, those terms:

- 🙋 Allow downloading, copying and sharing for **personal or non-commercial use**, without changes and with copyright notices kept.
- 🏫 Give **K-12 schools, universities and community colleges** permission for classroom use, if TI is named as the source with the credit line **"Courtesy of Texas Instruments."**
- 🚫 Prohibit scraping and data mining.

The [`LICENSE`](LICENSE) file in this repository (MIT) can only cover original material written for this project. It does **not** apply to TI documents, software, logos or trademarks.

[⬆️ Back to contents](#contents)

---

<a id="glossary"></a>

## 📖 Glossary

| Term                   | Plain meaning                                                             |
| ---------------------- | ------------------------------------------------------------------------- |
| **Accuracy**           | Closeness to the true value                                               |
| **ADC**                | Turns an analog signal into numbers                                       |
| **Anode**              | Diode terminal that current normally enters                               |
| **Bandwidth**          | Range of frequencies handled                                              |
| **Baud**               | Symbol rate of a serial link                                              |
| **Bypass capacitor**   | Capacitor placed close to a chip's supply pin                             |
| **Cathode**            | Diode terminal that current normally leaves                               |
| **DAC**                | Turns numbers into an analog signal                                       |
| **Duty cycle**         | Fraction of each period that a signal is on                               |
| **Efficiency**         | Useful output power divided by input power                                |
| **ESD**                | Electrostatic discharge, which can damage chips                           |
| **EVM**                | Evaluation module, a board for trying a part                              |
| **Firmware**           | Software stored in a device                                               |
| **Frequency**          | Cycles per second, in hertz                                               |
| **GPIO**               | A pin that software can read or control                                   |
| **Ground**             | The circuit's voltage reference                                           |
| **Hysteresis**         | Different switching points for rising and falling signals                 |
| **IC**                 | Integrated circuit, or chip                                               |
| **Impedance**          | Opposition to alternating current                                         |
| **Interrupt**          | Signal that makes a processor handle an event                             |
| **Jitter**             | Variation in signal timing                                                |
| **Latency**            | Delay before a response                                                   |
| **LDO**                | A regulator that can work with a small input-to-output voltage difference |
| **MCU**                | A small computer on one chip                                              |
| **Noise**              | Unwanted variation in a signal                                            |
| **Offset**             | A constant error                                                          |
| **Open-drain**         | Output that can only pull low                                             |
| **Package**            | The chip's physical case and pins                                         |
| **PCB**                | Printed circuit board                                                     |
| **Precision**          | Repeatability of readings                                                 |
| **Pull-up**            | Resistor that holds a line high                                           |
| **PWM**                | Rapid on-off switching with an adjustable on-time                         |
| **Quiescent current**  | Current drawn while idle                                                  |
| **Reference**          | Known voltage used for comparison                                         |
| **Register**           | Small storage location inside a chip                                      |
| **RF**                 | Radio frequency                                                           |
| **Ripple**             | Small periodic variation on a supply                                      |
| **Schematic**          | Diagram of electrical connections                                         |
| **Thermal resistance** | Temperature rise per watt                                                 |
| **Tolerance**          | Allowed variation from the stated value                                   |

[⬆️ Back to contents](#contents)

---

<a id="faq"></a>

## ❓ FAQ

**🙋 Is this an official TI project?**
No. It is an independent community guide.

**📂 Are TI documents stored here?**
No. Visit ti.com for current official versions.

**🔎 How do I find a document?**
Search the part number on ti.com, then open its technical documentation section.

**🐣 I am a complete beginner. Where do I start?**
Start with an LED, a resistor and a low-voltage supply. Then follow the learning path.

**🔁 Can I swap one chip for another with a similar name?**
Not without comparing the full part number, package, pins and ratings.

**🌐 Can I translate the documents?**
Ask TI for permission first. Writing your own explanation in your language is a great alternative.

[⬆️ Back to contents](#contents)

---

<a id="contributing"></a>

## 🤝 Contributing

Everyone is welcome! 💙

- ✏️ Fix a mistake or improve an explanation
- 🧪 Share a project you tested yourself
- 🌐 Translate **this guide**
- 🧑‍🏫 Add a lesson plan
- 🔗 Add links to official sources

**Please:** write in your own words, never upload TI PDFs or copied pages, mention safety, and be kind to beginners.

[⬆️ Back to contents](#contents)

---

<a id="a-final-word"></a>

## 🌈 A final word

Every engineer was once a beginner staring at a page that made no sense. Pick one part. Read one page. Build one thing. Then help one person do the same. 🚀

**Happy learning, repairing and building!** ⚡📚🔧

[⬆️ Back to contents](#contents)

---

<a id="step-by-step-getting-started-guide"></a>

## 🚀 Step-by-Step Getting Started Guide

Follow these steps to clone the archive and run the collector headlessly on a server without a desktop environment.

### 🖥️ Run Headlessly on a Server (No Desktop)

```bash
# Install required applications
sudo apt-get install bash git ghostscript coreutils util-linux findutils grep sed gawk psmisc openssh-client ca-certificates python3 python3-pip python3-venv python3-lxml python3-psutil iputils-ping xvfb nodejs qpdf -y

# Clone the repository
git clone --depth 1 https://github.com/CoreData-Labs/ti-com-documentation

# Enter the folder
cd ti-com-documentation

# Create a virtual environment
python3 -m venv .venv

# Activate the virtual environment
source .venv/bin/activate

# Install the Python packages required by the project.
pip install -r requirements.txt

# Install the required Python packages
pip install playwright invisible-playwright pymupdf

# Install Playwright system dependencies
playwright install --with-deps

# Install Playwright Chromium
playwright install chromium

# Install Invisible-Playwright Engine
invisible-playwright fetch

# Run the script
python3 main.py

# Optional virtual framebuffer fallback:
xvfb-run -a python3 main.py
```

[⬆️ Back to contents](#contents)

---
