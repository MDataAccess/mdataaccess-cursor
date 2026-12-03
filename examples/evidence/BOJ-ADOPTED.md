# Bank of Japan: adopted rate versus dissent

The automatic question mode of the offline evidence preview now recognizes the adopted overnight-rate directive on a narrow set of Bank of Japan HTML statements. The source has to be an official `www.boj.or.jp` policy statement under `/en/mopo/mpmdeci/state_YYYY/`. The selector requires a unique Board-decision marker, the main directive's exact wording immediately after it, and a separate voting-note boundary. It does not use the voting note to answer the adopted-rate question. Missing structure, competing candidates, and questions explicitly about proposals or dissent cause an abstention. Matched citations are tagged `adopted_guidance`.

## Results on three new BOJ HTML statements

For each release, we ran one literal overnight-call-rate question, one specified interbank-rate paraphrase, and one question asking what dissent proposed. These are three documents and repeated question types, not nine independent documents. We replayed the same flat text extraction as `/read`, with no live API call or payment.

| Official statement | Adopted rate from source | Old: target questions | Revised: target questions | Revised: dissent question |
| --- | --- | ---: | ---: | --- |
| [19 Sep 2025](https://www.boj.or.jp/en/mopo/mpmdeci/state_2025/k250919a.htm) | 0.50% | 0/2 | 2/2 | Abstained |
| [30 Oct 2025](https://www.boj.or.jp/en/mopo/mpmdeci/state_2025/k251030a.htm) | 0.50% | 0/2 | 2/2 | Abstained |
| [19 Mar 2026](https://www.boj.or.jp/en/mopo/mpmdeci/state_2026/k260319a.htm) | 0.75% | 0/2 | 2/2 | Abstained |

The prior selector also abstained on all three dissent questions. The revised selector did not recover the dissenting rate: abstention is intentional because that question is outside this mode. All 17 local tests passed, including fixtures with the same formal wording in the voting note, a missing vote marker, and nonunique main-section candidates.

### Try it with saved read results

Use a saved, unwrapped response for any of the source URLs above. This command uses automatic matching; do not supply literal anchors if you want the source-specific rule.

```sh
python examples/evidence/read_evidence.py saved-boj-read.json --question "What was the unsecured overnight interbank rate target?"
```

This is support for a single document pattern, not general decision understanding. Live `/read`, prices and settlement remain unchanged.
