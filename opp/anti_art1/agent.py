import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from matador import make_anti  # noqa: E402

Agent = make_anti(1)
