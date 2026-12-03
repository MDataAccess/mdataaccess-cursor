# Evidence recall revision: fresh-source check

The offline preview now recognizes day-first dates and percentage points, can infer literal anchors from a question, and can use a few narrowly scoped rules on the ECB, SNB and BOJ domains. Multiple plausible passages still produce an abstention. No live API or payment behavior changed.

## Result on 12 new questions

These four official HTML releases were not part of the original 20-question benchmark. This is a small, targeted regression follow-up, not a representative population. The questions and reference key were stored separately before running the selectors. The baseline is the same deterministic Chromium-text ranker from the earlier test; it is not a live language model or web search. The original and revised versions saw the same snapshots.

| Outcome | Original preview | Revised preview | Browser-text baseline |
| --- | ---: | ---: | ---: |
| Correct citations (8 supported) | 2 | 4 | 5 |
| Missed supported questions | 6 | 4 | 3 |
| Correct abstentions (4 unsupported) | 4 | 4 | 3 |
| Unsupported citations | 0 | 0 | 1 |

The revision recovered an ECB effective date and the SNB sight-deposit discount. It still missed four supported questions. In the BOJ document, an adopted directive and a separate proposal both mention the rate; even after an alias match, the selector correctly refuses to choose between distinct passages. The next useful change is to identify adopted decisions versus dissent or proposals in the source structure, not to disable ambiguity checking.

**Release decision: keep it offline.** This test shows better recall without losing abstention on these cases. It does not show better end-to-end performance or equivalent accuracy to a real browser agent.

## Reproduction

The [questions and sources](revision-questions.json), [separate scoring key](revision-key.json), and [per-case results](revision-results.json) are available. Save each official page as `<source>.html` under a snapshots directory. With BeautifulSoup, lxml, Playwright and Chromium installed, compare the pinned original at commit `b0d33e8d793386a9550bc9b8d690c32312526b87` to the checked-out revision:

```sh
git show b0d33e8d793386a9550bc9b8d690c32312526b87:examples/evidence/read_evidence.py > /tmp/original-read-evidence.py
python examples/evidence/read_evidence_revision_check.py original examples/evidence/revision-questions.json /path/to/snapshots /tmp/original.json --original /tmp/original-read-evidence.py --chromium /path/to/chromium
python examples/evidence/read_evidence_revision_check.py revised examples/evidence/revision-questions.json /path/to/snapshots /tmp/revised.json --original /tmp/original-read-evidence.py --chromium /path/to/chromium
python examples/evidence/read_evidence_holdout.py score /tmp/original.json examples/evidence/revision-key.json
python examples/evidence/read_evidence_holdout.py score /tmp/revised.json examples/evidence/revision-key.json
```
