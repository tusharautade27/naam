"""CLI script to generate Name Atlas splits and statistics."""

import json
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.datasets.name_atlas import export_name_atlas

if __name__ == "__main__":
    stats = export_name_atlas()
    print(json.dumps(stats, indent=2))
