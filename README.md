# 🖥️ Terminal Serial Viewer & Dashboard

A Python-based cross-platform terminal interface for serial communication. This tool enables users to list and select available serial ports, auto-detect or manually select baud rates, log serial data with timestamps, and interact via a command-line dashboard with advanced control features.

## ✨ Features

* 🔌 **List and select serial ports** dynamically across platforms (Linux, Windows, macOS)
* 🚀 **Auto-detect baud rates** from live data streams
* 📝 **Real-time logging** with optional timestamps
* 🧭 **Interactive dashboard** for controlling the data stream:

  * Pause/resume data
  * Toggle timestamps
  * View real-time entry count
  * Help and exit commands
* 📁 **Organized log storage** in a dedicated `logs/` directory
* 🧵 Multithreaded data reading to ensure non-blocking performance

## 📦 Requirements

* Python 3.7+
* `pyserial`

### Install required packages

```bash
pip install pyserial
```

## 🚀 Usage

Run the program from the command line:

```bash
python SeriDash.py
```

### Main Menu Options

* **Start Serial Dashboard** – Launch the terminal UI and start monitoring.
* **Exit** – Quit the application.

### 🧭 Dashboard Commands

| Command       | Description                                  |
| ------------- | -------------------------------------------- |
| `pause`       | Pause the incoming serial data stream        |
| `resume`      | Resume the data stream                       |
| `stats`       | Show the total number of received entries    |
| `toggle_time` | Enable or disable timestamps in the output   |
| `exit`        | Exit the dashboard and close the serial port |
| `help`        | Display a list of available commands         |

## 📂 Log Files

Logs are stored under the `logs/` directory in the following format:

```
serial_log_<PORT>_<YYYYMMDD_HHMMSS>.txt
```

## 🛠️ Project Structure

* `SeriDash.py` – Main application file with serial terminal logic
* `Logger.py` – Logging utility 


## 📄 License

This project is licensed under the MIT License. See `LICENSE` for more information.
