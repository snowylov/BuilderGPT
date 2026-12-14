"""Build the standalone, offline browser trial from its two question decks."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def build():
    decks = {}
    for name in ("pilot", "tasks"):
        tasks = json.loads((ROOT / f"{name}.json").read_text(encoding="utf-8"))
        if not tasks or any(
            not isinstance(task.get(field), str) or not task[field].strip()
            for task in tasks for field in ("id", "prompt", "answer")
        ):
            raise ValueError(f"{name} requires nonempty string ids, prompts and answers")
        if len({task["id"] for task in tasks}) != len(tasks):
            raise ValueError(f"Duplicate ids in {name}")
        decks[name] = tasks
    embedded = json.dumps(decks, ensure_ascii=True, separators=(",", ":")).replace("<", r"\u003c")
    template = (ROOT / "template.html").read_text(encoding="utf-8")
    if template.count("{{DECKS}}") != 1:
        raise ValueError("Expected one deck placeholder in template.html")
    (ROOT / "trial.html").write_text(template.replace("{{DECKS}}", embedded), encoding="utf-8")


if __name__ == "__main__":
    build()
