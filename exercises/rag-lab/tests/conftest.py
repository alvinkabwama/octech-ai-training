"""Make ``rag_lab`` importable from these tests, the same way the notebooks do it."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
