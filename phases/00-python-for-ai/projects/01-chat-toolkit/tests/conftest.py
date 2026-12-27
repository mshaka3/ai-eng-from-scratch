import sys
from pathlib import Path

# Make the Project's package (`chat_toolkit`) importable from the tests.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
