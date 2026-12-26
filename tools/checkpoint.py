import json
from pathlib import Path
from typing import Any, Optional

CHECKPOINT_DIR = Path(".adk") / "checkpoints"


def save_checkpoint(run_id: str, step: str, data: Any) -> None:
    """Persist a completed step's output so a failed run can resume."""
    CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
    path = CHECKPOINT_DIR / f"{run_id}.json"
    state: dict[str, Any] = {}
    if path.exists():
        try:
            state = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            state = {}
    state[step] = data
    path.write_text(json.dumps(state, indent=2, default=str), encoding="utf-8")


def load_checkpoint(run_id: str, step: str) -> Optional[Any]:
    """Load a previously checkpointed step output if available."""
    path = CHECKPOINT_DIR / f"{run_id}.json"
    if not path.exists():
        return None
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
        return state.get(step)
    except json.JSONDecodeError:
        return None
