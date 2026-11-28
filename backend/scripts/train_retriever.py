"""CLI script to train the Cross-Script Retriever and compare untrained vs trained."""

import json
from pathlib import Path
import sys

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.agents.retriever.encoder import CrossScriptEncoder
from app.agents.retriever.index import evaluate_retriever
from app.agents.retriever.trainer import train_contrastive_retriever

if __name__ == "__main__":
    untrained = CrossScriptEncoder(projection=None)
    before = evaluate_retriever(split="test", encoder=untrained)

    trained = train_contrastive_retriever()
    after = evaluate_retriever(split="test", encoder=trained["encoder"])

    print(json.dumps({
        "training_final": trained["metadata"]["final_metrics"],
        "untrained_test": before,
        "trained_test": after,
    }, indent=2))
