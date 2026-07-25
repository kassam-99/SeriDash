
import argparse
import platform
import time
import serial
import serial.tools.list_ports
import string
import os
from datetime import datetime
from threading import Thread, Event, Lock
from queue import Queue, Full, Empty

from Logger import Logs

# Maximum number of entries retained in the in-memory queue. Prevents
# unbounded memory growth when the consumer (stats) never drains it.
MAX_QUEUE_SIZE = 10000















class Terminal_Viewer:
    
    def __init__(self, _showtime=True):
        self.showtime = _showtime
        self.log_terminal = Logs()
        # self.report_generator = Report_Generator()
        self.common_baud_rates = [
            9600, 9700, 19200, 38400, 57600, 74880, 115200, 230400, 250000, 500000, 1000000
        ]
        # Running total of entries received, tracked separately from the
        # queue (which is bounded) so stats stay accurate over long sessions.
        self._entry_count = 0
        self._count_lock = Lock()
        self.log_terminal.LogEngine("Logs_Terminal", "Terminal_Viewer")
        
    
    def check_system_type(self):
        system_platform = platform.system().lower()
        platform_mapping = {
            'linux': 'Linux',
            'windows': 'Windows',
            'darwin': 'Mac',
        }
        return platform_mapping.get(system_platform, 'Unknown')
    
    
    def list_serial_ports(self):
        ports = serial.tools.list_ports.comports()
        ports_list = [(port.device, port.description) for port in ports]
        return ports_list 
        
        
    def choose_serial_port(self, ports):
        if not ports:
            self.log_terminal.print_and_log("[\u001b[31m!\u001b[0m] No serial ports available.", message_type="error")
            return None
        self.log_terminal.print_and_log("[\u001b[35m*\u001b[0m] Available Serial Ports:", message_type="info")
        for idx, (device, description) in enumerate(ports):
            self.log_terminal.print_and_log(f"[\u001b[36m{idx}\u001b[0m]  {device} - {description}", message_type="info")
             
        while True:
            try:
                choice = int(input("\n[\u001b[35m>\u001b[0m] Select port number: "))
                if 0 <= choice < len(ports):
                    selected_port = ports[choice][0]
                    self.log_terminal.print_and_log(f"[\u001b[34m+\u001b[0m] Selected port: {selected_port}", message_type="info")
                    return selected_port
                else:
                    self.log_terminal.print_and_log("[\u001b[31m!\u001b[0m] Invalid number. Try again.", message_type="warning")
            except ValueError:
                self.log_terminal.print_and_log("[\u001b[31m!\u001b[0m] Please enter a valid number.", message_type="error")
                
    
    def generate_log_filename(self, port_name):
        now = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_port_name = port_name.replace('/', '_').replace('\\', '_')
        log_dir = "logs"
        os.makedirs(log_dir, exist_ok=True)
        log_filename = os.path.join(log_dir, f"serial_log_{safe_port_name}_{now}.txt")
        self.log_terminal.print_and_log(f"[\u001b[32m✓\u001b[0m] Log file created: {log_filename}", message_type="info")
        return log_filename
        

    def safe_decode(self, line):
        try:
            decoded = line.decode('utf-8').strip()
            # Skip empty or non-printable strings
            if decoded and all(c in string.printable for c in decoded):
                return decoded
            return None
        except UnicodeDecodeError:
            try:
                decoded = line.decode('latin1', errors='ignore').strip()
                if decoded and all(c in string.printable for c in decoded):
                    return decoded
                return None
            except Exception:
                return None

    def _enqueue(self, queue, entry):
        """Add an entry to a bounded queue, dropping the oldest if full."""
        try:
            queue.put_nowait(entry)
        except Full:
            try:
                queue.get_nowait()  # drop oldest to make room
                queue.put_nowait(entry)
            except (Empty, Full):
                pass


    def read_serial_data(self, ser, pause_flag, queue, log_file, stop_event):
        while not stop_event.is_set():
            if not pause_flag.is_set():
                time.sleep(0.1)
                continue
            try:
                waiting = ser.in_waiting
            except (OSError, serial.SerialException) as e:
                self.log_terminal.print_and_log(
                    f"[\u001b[31m!\u001b[0m] Serial port error, stopping reader: {e}",
                    message_type="error"
                )
                stop_event.set()
                break
            if waiting > 0:
                try:
                    line = ser.readline()
                except (OSError, serial.SerialException) as e:
                    self.log_terminal.print_and_log(
                        f"[\u001b[31m!\u001b[0m] Serial read error, stopping reader: {e}",
                        message_type="error"
                    )
                    stop_event.set()
                    break
                decoded = self.safe_decode(line)
                if decoded:
                    if self.showtime:
                        timestamp = datetime.now().strftime("%H:%M:%S")
                        entry = f"[{timestamp}] {decoded}"
                    else:
                        entry = decoded
                    self.log_terminal.print_and_log(entry, message_type="info")
                    log_file.write(entry + "\n")
                    log_file.flush()
                    with self._count_lock:
                        self._entry_count += 1
                    self._enqueue(queue, entry)
            else:
                # No data available: sleep briefly to avoid a busy CPU loop.
                time.sleep(0.05)
 


    def detect_baud_rate(self, port, timeout=1.5, test_duration=1.0):
        self.log_terminal.print_and_log(f"[\u001b[34m+\u001b[0m] Entering detect_baud_rate for {port}", message_type="info")
        self.log_terminal.print_and_log(f"[\u001b[35m*\u001b[0m] Detecting baud rate on {port}...", message_type="info")

        for baud in self.common_baud_rates:
            try:
                with serial.Serial(port, baudrate=baud, timeout=timeout) as ser:
                    time.sleep(test_duration)
                    data = ser.read(ser.in_waiting or 64)

                    if data:
                        try:
                            decoded = data.decode('ascii', errors='ignore')
                            if not decoded:
                                # All bytes were non-ASCII and dropped; wrong baud.
                                continue
                            printable_ratio = sum(c in string.printable for c in decoded) / len(decoded)
                            if printable_ratio > 0.8:
                                self.log_terminal.print_and_log(
                                    f"[\u001b[32m✓\u001b[0m] Detected Baud Rate: {baud} (printable: {printable_ratio:.2f})",
                                    message_type="info"
                                )
                                return baud
                        except UnicodeDecodeError:
                            continue
            except serial.SerialException as e:
                self.log_terminal.print_and_log(f"[\u001b[31m!\u001b[0m] Serial error at {baud}: {e}", message_type="error")
            except Exception as e:
                self.log_terminal.print_and_log(f"[\u001b[31m!\u001b[0m] Unexpected error: {e}", message_type="error")

        self.log_terminal.print_and_log("[\u001b[31m!\u001b[0m] Could not detect baud rate.", message_type="warning")
        return None


    def choose_baud_rate(self):
        self.log_terminal.print_and_log("[\u001b[35m*\u001b[0m] Common Baud Rates:", message_type="info")
        for idx, rate in enumerate(self.common_baud_rates):
            self.log_terminal.print_and_log(f"[\u001b[36m{idx}\u001b[0m] {rate} bps", message_type="info")

        while True:
            choice = input("[\u001b[35m>\u001b[0m] Select a baud rate index or 'm' for manual: ").strip().lower()
            if choice == 'm':
                manual_input = input("[\u001b[35m>\u001b[0m] Enter custom baud rate (e.g., 74880): ").strip()
                if manual_input.isdigit():
                    return int(manual_input)
                else:
                    self.log_terminal.print_and_log("[\u001b[31m!\u001b[0m] Invalid input. Must be a number.", message_type="error")
            elif choice.isdigit() and 0 <= int(choice) < len(self.common_baud_rates):
                return self.common_baud_rates[int(choice)]
            else:
                self.log_terminal.print_and_log("[\u001b[31m!\u001b[0m] Invalid choice. Try again.", message_type="warning")


    def open_serial_port(self, _port, _baud_rate):
        try:
            ser = serial.Serial(_port, baudrate=_baud_rate, timeout=1)
            self.log_terminal.print_and_log(
                f"[\u001b[32m✓\u001b[0m] Opened serial port {_port} @ {_baud_rate} bps",
                message_type="info"
            )
            return ser
        except serial.SerialException as e:
            self.log_terminal.print_and_log(
                f"[\u001b[31m!\u001b[0m] Failed to open serial port: {e}",
                message_type="error"
            )
            return None


    def run_terminal_viewer(self, _enable_pause_resume=False):
        ports = self.list_serial_ports()
        if not ports:
            self.log_terminal.print_and_log("[\u001b[31m!\u001b[0m] No serial ports found.", message_type="error")
            return

        port = self.choose_serial_port(ports)
        if not port:
            return

        choice = input("[\u001b[35m>\u001b[0m] Auto-detect baud rate? (y/n): ").strip().lower()
        if choice == 'y':
            baud_rate = self.detect_baud_rate(port)
            if not baud_rate:
                baud_rate = self.choose_baud_rate()
        else:
            baud_rate = self.choose_baud_rate()

        ser = self.open_serial_port(port, baud_rate)
        if not ser:
            return

        log_filename = self.generate_log_filename(port)
        with open(log_filename, "w", encoding="utf-8") as log_file:
            pause_flag = Event()
            if _enable_pause_resume:
                pause_flag.clear()  # Start paused
            else:
                pause_flag.set()
            message_queue = Queue(maxsize=MAX_QUEUE_SIZE)
            stop_event = Event()
            reader_thread = Thread(
                target=self.read_serial_data,
                args=(ser, pause_flag, message_queue, log_file, stop_event),
                daemon=True
            )
            reader_thread.start()

            self.log_terminal.print_and_log("[\u001b[35m*\u001b[0m] Reading started. Press Ctrl+C to stop.", message_type="info")
            if _enable_pause_resume:
                self.log_terminal.print_and_log("[\u001b[31m!\u001b[0m] Stream paused. Type 'resume' to start.", message_type="warning")

            try:
                if _enable_pause_resume:
                    while True:
                        cmd = input("[\u001b[35m>\u001b[0m] Command: ").strip().lower()
                        if cmd == "pause":
                            pause_flag.clear()
                            self.log_terminal.print_and_log("[\u001b[35m*\u001b[0m] Paused.", message_type="warning")
                        elif cmd == "resume":
                            pause_flag.set()
                            self.log_terminal.print_and_log("[\u001b[35m*\u001b[0m] Resumed.", message_type="info")
                        elif cmd == "exit":
                            self.log_terminal.print_and_log("[\u001b[35m*\u001b[0m] Exiting viewer.", message_type="warning")
                            break
                else:
                    while True:
                        time.sleep(0.1)
            except KeyboardInterrupt:
                self.log_terminal.print_and_log("[\u001b[31m!\u001b[0m] Keyboard interrupt received.", message_type="error")
            finally:
                stop_event.set()
                if reader_thread.is_alive():
                    reader_thread.join(timeout=2)
                if ser.is_open:
                    ser.close()







class TerminalDashboard(Terminal_Viewer):
    def __init__(self, _showtime=True):
        super().__init__(_showtime=_showtime)
        self.queue = Queue(maxsize=MAX_QUEUE_SIZE)
        self.reader_thread = None
        self.pause_flag = Event()
        self.pause_flag.clear()  # Start paused
        self.ser = None
        self.stop_event = Event()  # <--- Fix added here



    def start_dashboard(self, port=None, baud_rate=None, autodetect=False):
        if port is None:
            ports = self.list_serial_ports()
            if not ports:
                self.log_terminal.print_and_log("[\u001b[31m!\u001b[0m] No serial ports found.", message_type="error")
                return
            port = self.choose_serial_port(ports)
            if not port:
                return

        if baud_rate is None:
            if not autodetect:
                answer = input("[\u001b[35m>\u001b[0m] Auto-detect baud rate? (y/n): ").strip().lower()
                autodetect = (answer == 'y')
            if autodetect:
                baud_rate = self.detect_baud_rate(port)
                if not baud_rate:
                    baud_rate = self.choose_baud_rate()
            else:
                baud_rate = self.choose_baud_rate()

        self.ser = self.open_serial_port(port, baud_rate)
        if not self.ser:
            return

        log_filename = self.generate_log_filename(port)
        with open(log_filename, "w", encoding="utf-8") as log_file:
            self.stop_event.clear()
            self.reader_thread = Thread(
                target=self.read_serial_data,
                args=(self.ser, self.pause_flag, self.queue, log_file, self.stop_event),
                daemon=True
            )

            self.reader_thread.start()

            self.log_terminal.print_and_log("[\u001b[35m*\u001b[0m] Dashboard started. Commands: pause, resume, stats, toggle_time, exit, help", message_type="info")
            self.handle_commands()


    def handle_commands(self):
        commands = {
            "pause": lambda: (
                self.pause_flag.clear(),
                self.log_terminal.print_and_log("[\u001b[35m*\u001b[0m] Stream paused.", message_type="warning"),
                self.display_help()
            ),
            "resume": lambda: (
                self.pause_flag.set(),
                self.log_terminal.print_and_log("[\u001b[35m*\u001b[0m] Stream resumed.", message_type="info")
            ),
            "stats": lambda: self.display_stats(),
            "toggle_time": lambda: self.toggle_timestamp(),
            "exit": lambda: (
                self.log_terminal.print_and_log("[\u001b[35m*\u001b[0m] Exiting dashboard.", message_type="warning"),
                False
            ),
            "help": lambda: self.display_help()
        }
        self.display_help()
        
        try:
            while True:
                cmd = input("[\u001b[35m>\u001b[0m] Command: ").strip().lower()
                if cmd in commands:
                    result = commands[cmd]()
                    if result is False:
                        break
                else:
                    self.log_terminal.print_and_log("[\u001b[31m!\u001b[0m] Unknown command. Type 'help' for commands.", message_type="error")
        except KeyboardInterrupt:
            self.log_terminal.print_and_log("[\u001b[31m!\u001b[0m] Keyboard interrupt received.", message_type="error")
            
        finally:
            self.stop_event.set()
            if self.reader_thread and self.reader_thread.is_alive():
                self.reader_thread.join()
            if self.ser and self.ser.is_open:
                self.ser.close()
    
        

    def display_stats(self):
        with self._count_lock:
            count = self._entry_count
        self.log_terminal.print_and_log(f"[\u001b[35m*\u001b[0m] Entries received: {count}", message_type="info")


    def toggle_timestamp(self):
        self.showtime = not self.showtime
        state = "enabled" if self.showtime else "disabled"
        self.log_terminal.print_and_log(f"[\u001b[35m*\u001b[0m] Timestamps {state}.", message_type="info")


    def display_help(self):
        help_text = [
            "[\u001b[35m*\u001b[0m] Available commands:",
            "  pause       - Pause the serial data stream.",
            "  resume      - Resume the serial data stream.",
            "  stats       - Display the number of received data entries.",
            "  toggle_time - Enable or disable timestamps in the output.",
            "  exit        - Exit the dashboard and close the serial port.",
            "  help        - Show this help message."
        ]
        for line in help_text:
            self.log_terminal.print_and_log(line, message_type="info")












def main_menu(showtime=True, autodetect=False):
    while True:
        print("\n[\u001b[35m*\u001b[0m] Main Menu:")
        print("[1] Start Serial Dashboard")
        print("[2] Exit")
        try:
            choice = input("[\u001b[35m>\u001b[0m] Enter your choice: ").strip()
            if choice == '1':
                dashboard = TerminalDashboard(_showtime=showtime)
                try:
                    dashboard.start_dashboard(autodetect=autodetect)
                except KeyboardInterrupt:
                    dashboard.log_terminal.print_and_log(
                        "[\u001b[31m!\u001b[0m] Returning to main menu...", message_type="warning"
                    )
                    if dashboard.ser:
                        dashboard.ser.close()
            elif choice == '2':
                print("[\u001b[35m*\u001b[0m] Goodbye!")
                break
            else:
                print("[\u001b[31m!\u001b[0m] Invalid choice. Try again.")
        except KeyboardInterrupt:
            print("\n[\u001b[35m*\u001b[0m] Exiting...")
            break

def _env_int(name):
    value = os.environ.get(name)
    try:
        return int(value) if value else None
    except ValueError:
        return None


def parse_args():
    parser = argparse.ArgumentParser(
        prog="SeriDash",
        description="SeriDash - a cross-platform terminal serial-port viewer and dashboard."
    )
    parser.add_argument(
        "-p", "--port", default=os.environ.get("SERIDASH_PORT"),
        help="Serial port device, e.g. /dev/ttyUSB0 or COM3. "
             "Defaults to $SERIDASH_PORT, or interactive selection if unset."
    )
    parser.add_argument(
        "-b", "--baud", type=int, default=_env_int("SERIDASH_BAUD"),
        help="Baud rate, e.g. 115200. Defaults to $SERIDASH_BAUD, "
             "or prompt / auto-detect if unset."
    )
    parser.add_argument(
        "-a", "--auto-detect", action="store_true",
        help="Auto-detect the baud rate instead of prompting."
    )
    parser.add_argument(
        "--no-timestamp", action="store_true",
        help="Do not prefix log entries with a timestamp."
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    showtime = not args.no_timestamp
    if args.port or args.baud:
        dashboard = TerminalDashboard(_showtime=showtime)
        try:
            dashboard.start_dashboard(
                port=args.port, baud_rate=args.baud, autodetect=args.auto_detect
            )
        except KeyboardInterrupt:
            dashboard.log_terminal.print_and_log(
                "[\u001b[35m*\u001b[0m] Exiting...", message_type="warning"
            )
            if dashboard.ser and dashboard.ser.is_open:
                dashboard.ser.close()
    else:
        main_menu(showtime=showtime, autodetect=args.auto_detect)
