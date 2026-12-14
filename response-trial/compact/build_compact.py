"""Rebuild the standalone comparison and its input-only token audit."""
from hashlib import sha256
import csv
import json
from base64 import b64encode
from pathlib import Path
import html
import tiktoken

HERE = Path(__file__).resolve().parent
BASE = "\n\nEnd your response with a plain text line in the format FINAL: value. No Markdown on that line."
SHORT = "\nVerify all constraints. Answer only."


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def build():
    enc = tiktoken.get_encoding("o200k_base")
    def count(text):
        return len(enc.encode_ordinary(text))
    original = sum([load(HERE.parent / f"{x}.json") for x in ("pilot", "tasks")], [])
    short = load(HERE / "questions.json")
    if list(short) != [t["id"] for t in original]:
        raise ValueError("Task IDs or ordering changed")
    deck = []
    totals = [0] * 4
    with (HERE / "audit.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["task_id", "baseline_input", "compact_input", "original_body", "compact_body"])
        for t in original:
            name = t["id"]
            a, b = t["prompt"], short[name].removesuffix(" Give an integer.")
            suffix = SHORT if b == short[name] else "\nVerify all constraints. Integer only."
            if not b.strip() or b != b.strip():
                raise ValueError(name)
            nums = list(map(count, (a + BASE, b + suffix, a, b)))
            w.writerow([name, *nums])
            totals = [i+j for i,j in zip(totals, nums)]
            deck.append(dict(id=name, a=a+BASE, b=b+suffix, key=t["answer"], counts=nums[:2]))
        w.writerow(["TOTAL", *totals])
    print(totals)
    # Serialize the public vocabulary in rank order. The browser only needs token counts.
    ranks = sorted(enc._mergeable_ranks, key=enc._mergeable_ranks.get)
    assert all(enc._mergeable_ranks[t] == i for i,t in enumerate(ranks))
    pattern = enc._pat_str.replace("(?i:'s|'t|'re|'ve|'m|'ll|'d)", "(?:'(?:[sStTmMdD]|[rR][eE]|[vV][eE]|[lL][lL]))")
    data = dict(tasks=deck, totals=totals, pattern=pattern,
                ranks=" ".join(b64encode(x).decode() for x in ranks))
    page = (HERE / "template.html").read_text(encoding="utf-8")
    page = page.replace("{{LICENSE}}", html.escape((HERE / "LICENSE-tiktoken.txt").read_text()))
    payload = json.dumps(data, ensure_ascii=True).replace("<", r"\u003c")
    page = page.replace("{{VERSION}}", sha256(payload.encode()).hexdigest()[:16])
    page = page.replace("{{DATA}}", payload)
    (HERE / "compare.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    build()
