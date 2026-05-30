import os
import logging
import queue
import sys

# Thread-safe queue for the GUI log display
gui_log_queue = queue.Queue()

class GUIQueueHandler(logging.Handler):
    """
    Custom logging handler that puts log messages into a thread-safe queue.
    The Tkinter main thread will poll this queue to display logs dynamically.
    """
    def __init__(self, log_queue):
        super().__init__()
        self.log_queue = log_queue

    def emit(self, record):
        try:
            log_entry = self.format(record)
            self.log_queue.put(log_entry)
        except Exception:
            self.handleError(record)

def setup_logger():
    """
    Initializes the NEUVEXON Logger, adding file, console, and GUI queue handlers.
    """
    import config
    os.makedirs(config.LOG_DIR, exist_ok=True)

    logger = logging.getLogger("NEUVEXON")
    logger.setLevel(logging.DEBUG)

    # Avoid duplicate handlers if the setup function is called multiple times
    if not logger.handlers:
        # 1. File Handler (captures all debug info)
        try:
            file_handler = logging.FileHandler(config.LOG_FILE, encoding='utf-8')
            file_formatter = logging.Formatter('%(asctime)s [%(levelname)s] [%(threadName)s] %(message)s')
            file_handler.setFormatter(file_formatter)
            file_handler.setLevel(logging.DEBUG)
            logger.addHandler(file_handler)
        except Exception as e:
            print(f"Failed to initialize file logger: {e}", file=sys.stderr)

        # 2. Console Handler (for shell debugging output)
        console_handler = logging.StreamHandler(sys.stdout)
        console_formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s', datefmt='%H:%M:%S')
        console_handler.setFormatter(console_formatter)
        console_handler.setLevel(logging.INFO)
        logger.addHandler(console_handler)

        # 3. GUI Queue Handler (routes to scrollable GUI panel)
        queue_handler = GUIQueueHandler(gui_log_queue)
        queue_formatter = logging.Formatter('%(asctime)s | %(message)s', datefmt='%H:%M:%S')
        queue_handler.setFormatter(queue_formatter)
        queue_handler.setLevel(logging.INFO)
        logger.addHandler(queue_handler)

    return logger

# Singleton Instance
logger = setup_logger()
logger.info("NEUVEXON logger initialized.")
