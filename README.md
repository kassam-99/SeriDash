# 🖥️ SeriDash — Terminal Serial Viewer & Dashboard

A Python-based, cross-platform terminal interface for serial communication. SeriDash lets you list and select serial ports, auto-detect or choose a baud rate, log incoming serial data with timestamps, and control the live stream from an interactive command-line dashboard.

> This is a **terminal (CLI) tool**, not a web app. It reads whatever text your device sends over the serial port line-by-line — no fixed protocol is assumed, so it works with Arduino/ESP `Serial.println` output, IMU/sensor streams, GPS NMEA, or any other newline-delimited serial text.

## 🧩 How it works

A background reader thread pulls bytes off the serial port, decodes each line, and fans the result out to the terminal and the log file while incrementing a running entry counter. The interactive command loop stays responsive on the main thread and steers the reader (pause/resume/stop) while reporting stats.

```mermaid
flowchart LR
    SP["Serial Port<br/>(pyserial)"] -->|raw bytes| RT["Reader Thread<br/>read_serial_data()"]
    RT -->|"decode + optional timestamp"| CNT["Entry Counter<br/>_entry_count"]
    RT -->|print| TD["Terminal Display"]
    RT -->|"write + flush"| FL["File Logger<br/>logs/serial_log_*.txt"]
    CL["Command Loop<br/>pause · resume · stats<br/>toggle_time · exit · help"] -.->|"pause_flag / stop_event"| RT
    CNT -.->|stats count| CL
```

<!--
📸 Screenshot slot — drop a dashboard capture at docs/screenshots/dashboard.png
and uncomment the line below to show it here:
![SeriDash dashboard in action](docs/screenshots/dashboard.png)
-->

## ✨ Features

* 🔌 **List and select serial ports** dynamically across platforms (Linux, Windows, macOS)
* 🚀 **Auto-detect baud rates** from live data streams
* 📝 **Real-time logging** to `logs/` with optional timestamps
* 🧭 **Interactive dashboard** to control the stream (pause/resume, toggle timestamps, entry count, help, exit)
* ⌨️ **CLI flags & environment variables** for non-interactive startup
* 🧵 Multithreaded, non-blocking reader that streams to the terminal and log file without blocking the command loop
* 🛡️ Resilient parsing — malformed/partial/binary lines are skipped, and serial disconnects stop the reader cleanly

## 📦 Requirements

* Python 3.7+
* [`pyserial`](https://pypi.org/project/pyserial/)

### Install

```bash
pip install -r requirements.txt
# or:  pip install pyserial
```

## 🔌 Hardware

SeriDash reads anything that shows up as a serial port. Boards with a USB port plug in directly. Devices that only have TX and RX pins need a USB to TTL adapter.

![Arduino, ESP32 and a bare serial device connected to the PC](docs/wiring.png)

### Parts

<table>
  <tr>
    <td align="center" valign="top" width="25%"><img src="docs/components/arduino_uno.jpg" width="200" alt="Arduino Uno R3"><br><b>Arduino Uno</b><br>Plugs in directly</td>
    <td align="center" valign="top" width="25%"><img src="docs/components/esp32.jpg" width="200" alt="ESP32 dev board"><br><b>ESP32 dev board</b><br>Plugs in directly</td>
    <td align="center" valign="top" width="25%"><img src="docs/components/usb_ttl.jpg" width="200" alt="USB to UART adapter"><br><b>USB to TTL adapter</b><br>For devices with bare TX and RX pins</td>
    <td align="center" valign="top" width="25%"><img src="docs/components/gps.jpg" width="200" alt="u-blox NEO-6M GPS module"><br><b>GPS module</b><br>Example of such a device, it sends NMEA text</td>
  </tr>
</table>

The photos show the type of part, not this exact build. Credits: [docs/CREDITS.md](docs/CREDITS.md).

### Schematic

![Serial device through a USB to TTL adapter](docs/schematic_usb_ttl.svg)

![Boards with a USB port](docs/schematic_boards.svg)

## 🚀 Usage

### Interactive (menu-driven)

```bash
python3 SeriDash.py
```

You'll be prompted to pick a serial port and baud rate, then dropped into the dashboard.

### Non-interactive (CLI flags / env vars)

Provide a port and/or baud to skip the prompts:

```bash
python3 SeriDash.py --port /dev/ttyUSB0 --baud 115200
python3 SeriDash.py -p COM3 -a            # auto-detect baud
python3 SeriDash.py -p /dev/ttyACM0 --no-timestamp
```

| Flag              | Env var          | Description                                                       |
| ----------------- | ---------------- | ---------------------------------------------------------------- |
| `-p`, `--port`    | `SERIDASH_PORT`  | Serial device, e.g. `/dev/ttyUSB0` or `COM3`                     |
| `-b`, `--baud`    | `SERIDASH_BAUD`  | Baud rate, e.g. `115200`                                          |
| `-a`, `--auto-detect` | —            | Auto-detect the baud rate instead of prompting                   |
| `--no-timestamp`  | —                | Do not prefix log entries with a timestamp                       |

If neither `--port` nor `--baud` is given, SeriDash starts the interactive main menu.

### 🧭 Dashboard Commands

| Command       | Description                                  |
| ------------- | -------------------------------------------- |
| `pause`       | Pause the incoming serial data stream        |
| `resume`      | Resume the data stream                        |
| `stats`       | Show the total number of received entries    |
| `toggle_time` | Enable or disable timestamps in the output   |
| `exit`        | Exit the dashboard and close the serial port |
| `help`        | Display a list of available commands         |

## 📥 Expected serial format

SeriDash treats the port as a stream of **newline-terminated (`\n` / `\r\n`) UTF-8 (or Latin-1) text lines**. Each decoded, printable line becomes one entry. There is no required field structure — for example, an IMU sketch printing:

```
ax,ay,az,gx,gy,gz
0.01,-0.02,9.81,0.00,0.01,-0.01
```

works fine; SeriDash records each line verbatim. Non-printable/binary garbage (typically a baud mismatch) is skipped.

## 📂 Log files

Logs are written under `logs/` as:

```
serial_log_<PORT>_<YYYYMMDD_HHMMSS>.txt
```

Internal application logs are written under `Logs_Terminal/` and `main.log`. All of these are git-ignored.

## 🛠️ Project structure

* `SeriDash.py` — main application (serial terminal + dashboard logic)
* `Logger.py` — logging utility
* `requirements.txt` — Python dependencies
* `docs/` — wiring picture, schematics and part photos
* `docs/screenshots/` — place UI screenshots here (referenced from this README)

## 🧯 Troubleshooting

* **Permission denied on `/dev/ttyUSB0` (Linux):** add your user to the `dialout` group, then log out/in:
  ```bash
  sudo usermod -aG dialout $USER
  ```
* **No ports listed:** confirm the device is plugged in and the driver is loaded (`ls /dev/tty*` on Linux/macOS, Device Manager on Windows). A USB cable that is charge-only will not enumerate a port.
* **Garbled / non-printable output:** the baud rate is almost certainly wrong. Try `--auto-detect`, or pick the baud your firmware uses (common values: 9600, 57600, 74880, 115200).
* **Port busy / cannot open:** close any other program using the port (Arduino Serial Monitor, `screen`, `minicom`, another SeriDash instance).

## 📄 License

Released under the MIT License.

---

Built by **Kassam Dakhlalah** - Robotics & AI Developer, Dubai UAE. 
Portfolio: **[kassam-dakhlalah.com](https://kassam-dakhlalah.com)** | [CV](https://kassam-dakhlalah.com/assets/Kassam-Dakhlalah-CV.pdf)
