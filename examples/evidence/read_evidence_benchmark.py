"""Replay locally saved official HTML through the current read extraction shape."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from statistics import median
import sys

from bs4 import BeautifulSoup
from read_evidence import select_evidence


def main():
    here = Path(__file__).resolve().parent
    cases = json.loads((here / "read_evidence_cases.json").read_text(encoding="utf-8"))
    snapshots = {}
    outputs = []
    for case in cases:
        name, url, question, anchors, shape, expected = case
        if name not in snapshots:
            source = Path(sys.argv[1]) / (name + ".html")
            soup = BeautifulSoup(source.read_text(encoding="utf-8"), "lxml")
            for element in soup(["script", "style", "noscript", "svg", "iframe"]):
                element.decompose()
            text = soup.get_text(separator="\n", strip=True)
            snapshots[name] = {
                "provider": "mdataaccess", "results": [{"url": url, "text": text}],
                "trust": {"source_url": url, "source_type": "direct_webpage",
                          "retrieved_at": datetime.fromtimestamp(source.stat().st_mtime, timezone.utc).isoformat(),
                          "content_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()},
            }
        response = snapshots[name]
        result = select_evidence(response, question, anchors, shape)
        hit = result["citation"]
        passage = hit["quote"] if hit else ""
        body = response["results"][0]["text"]
        if hit:
            assert body[hit["start"]:hit["end"]] == passage
            assert hashlib.sha256(passage.encode()).hexdigest() == hit["quote_sha256"]
            assert result["source_url"] == url
        valid = expected.casefold() in " ".join(passage.casefold().split()) if expected else not hit
        outputs.append({"case": name, "question": question, "correct": valid, "status": result["status"],
                        "reason": result.get("reason"), "source_chars": len(body), "quote_chars": len(passage)})
    print(json.dumps(outputs, indent=2))
    ratios = [100*(1 - row["quote_chars"]/row["source_chars"]) for row in outputs if row["correct"] and row["quote_chars"]]
    print(f"{sum(row['correct'] for row in outputs)}/{len(outputs)} cases correct; median quote-only reduction {median(ratios):.2f}%")


if __name__ == "__main__":
    main()
