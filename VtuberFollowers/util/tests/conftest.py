import sys
from pathlib import Path

UTIL_DIR = Path(__file__).resolve().parent.parent
if str(UTIL_DIR) not in sys.path:
    sys.path.insert(0, str(UTIL_DIR))
