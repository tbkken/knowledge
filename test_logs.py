"""
Test logging configuration
"""
import logging
import sys

# Configure logging to file and console
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('perception_module_debug.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

print("Testing perception module with detailed logging...")
print("Logs will be written to: perception_module_debug.log")
print("=" * 60)

# Now import and run the example
from perception_module.example import main

if __name__ == "__main__":
    try:
        main()
    except UnicodeEncodeError:
        # Windows terminal encoding issue, but logging should work
        print("\n[Note: Console output has encoding issues, check log file for details]")
