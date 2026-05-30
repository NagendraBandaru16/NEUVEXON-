import tkinter as tk
from gui.dashboard import NeuvexonDashboard
from utils.logger import logger

def main():
    """
    Main entry point for NEUVEXON.
    Initializes the Tkinter root instance and launches the GUI Dashboard.
    """
    logger.info("==========================================")
    logger.info("Initializing NEUVEXON Control System...")
    logger.info("==========================================")
    
    try:
        # 1. Initialize Tkinter Root
        root = tk.Tk()
        
        # 2. Spin up Dashboard Application
        app = NeuvexonDashboard(root)
        
        # 3. Enter Tkinter Main GUI loop (Blocks until closed)
        root.mainloop()
        
    except Exception as e:
        logger.critical(f"Fatal crash in primary GUI execution thread: {e}", exc_info=True)
    finally:
        logger.info("NEUVEXON system shutdown finalized.")

if __name__ == "__main__":
    main()
