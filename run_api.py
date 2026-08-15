from __future__ import annotations

import sys
from pathlib import Path

import uvicorn


PROJECT_ROOT = Path(__file__).resolve().parent
SRC_PATH = PROJECT_ROOT / "src"
if str(SRC_PATH) not in sys.path:
    sys.path.insert(0, str(SRC_PATH))


if __name__ == "__main__":
    uvicorn.run("calculgeoide.api:app", host="127.0.0.1", port=8000, reload=False)
