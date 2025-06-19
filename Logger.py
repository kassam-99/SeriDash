import logging
import os
from datetime import datetime


class Logs:
    def __init__(self, default_log_level=logging.DEBUG, main_log_file="main.log"):
        self.default_log_level = default_log_level
        self.log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        self.mainloggerfile = main_log_file
        self.logger = None  # Placeholder for custom loggers

        # Initialize the main logger
        self.main_logger = logging.getLogger("MainLogger")
        self.main_logger.setLevel(self.default_log_level)

        # Remove existing handlers to avoid duplicates
        if self.main_logger.hasHandlers():
            self.main_logger.handlers.clear()

        os.makedirs(os.path.dirname(main_log_file), exist_ok=True) if os.path.dirname(main_log_file) else None
        main_handler = logging.FileHandler(self.mainloggerfile)
        main_handler.setLevel(self.default_log_level)
        formatter = logging.Formatter(self.log_format)
        main_handler.setFormatter(formatter)
        self.main_logger.addHandler(main_handler)

    def log_to_file(self, message, TypeLog):
        """Log messages using the main logger."""
        level_map = {
            "DEBUG": logging.DEBUG,
            "INFO": logging.INFO,
            "WARNING": logging.WARNING,
            "ERROR": logging.ERROR,
            "CRITICAL": logging.CRITICAL
        }
        log_level = level_map.get(TypeLog.upper(), logging.WARNING)
        self.main_logger.log(log_level, message)

    def checkpath(self, targetpath):
        """Check and return a cleaned-up log file path."""
        if not targetpath.lower().endswith('.log'):
            targetpath += '.log'

        abs_path = os.path.abspath(targetpath)
        log_dir = os.path.dirname(abs_path)
        os.makedirs(log_dir, exist_ok=True)
        return abs_path

    def LogEngine(self, log_name, log_path):
        """Set up a logger with a file."""
        self.logger = logging.getLogger(log_name)
        self.logger.setLevel(self.default_log_level)

        logfile = self.checkpath(log_path)
        if logfile:
            # Remove existing FileHandlers
            for handler in self.logger.handlers[:]:
                if isinstance(handler, logging.FileHandler):
                    self.logger.removeHandler(handler)

            handler = logging.FileHandler(logfile)
            handler.setLevel(self.default_log_level)
            formatter = logging.Formatter(self.log_format)
            handler.setFormatter(formatter)
            self.logger.addHandler(handler)

            self.log_to_file(f"Logger '{log_name}' initialized with file '{logfile}'", "INFO")

    def LogsMessages(self, message, message_type="info"):
        """Log messages with the specified logger if initialized."""
        if self.logger:
            message_type = message_type.lower()
            level_map = {
                "debug": self.logger.debug,
                "info": self.logger.info,
                "warning": self.logger.warning,
                "error": self.logger.error,
                "critical": self.logger.critical
            }
            log_method = level_map.get(message_type, self.logger.warning)
            if log_method == self.logger.warning and message_type not in level_map:
                self.logger.warning(f"Unknown log level '{message_type}', using 'warning' instead.")
            log_method(message)

    def print_and_log(self, message, message_type="info"):
        """Log and print messages simultaneously."""
        self.LogsMessages(message, message_type)
        print(message)


if __name__ == "__main__":
    logger = Logs()
    logger.LogEngine("ExampleLogger", "logs/ExampleLogger.log")
    logger.LogsMessages("This is a hidden message")
    logger.print_and_log("This is a test message.", message_type="info")
