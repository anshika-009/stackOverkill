"""Run the basic tests.

    python run_tests.py        every stage
    python run_tests.py 3      stage 3 only
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent

if sys.version_info < (3, 10):
    sys.exit("Python 3.10 or newer is required.")

if len(sys.argv) > 2 or sys.argv[1:] not in ([], ["1"], ["2"], ["3"], ["4"]):
    sys.exit(__doc__)

sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
start = ROOT / "tests" / (f"stage{sys.argv[1]}" if sys.argv[1:] else "")
suite = unittest.defaultTestLoader.discover(str(start), top_level_dir=str(ROOT))
result = unittest.TextTestRunner(verbosity=2).run(suite)
sys.exit(0 if result.wasSuccessful() else 1)
