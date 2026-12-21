# Open Commerce Radar: evidence reliability pilot

**Status:** exploratory engineering benchmark, not a peer-reviewed scientific study. No academic affiliation, funding, or model performance is asserted.

## Research question

Under what conditions does a language model preserve inventory quantities and abstain when structured evidence is incomplete or contradictory? Can an evidence-checking workflow retain accuracy while reducing manual review time on harder, mixed-format inputs?

The current CSV-only task deliberately has a deterministic solution. Claude is not needed for its arithmetic. This pilot establishes an executable minimum baseline before studying additional input formats.

## Reproduce

Python 3.10+, standard library only, from repository root:

```sh
python -m unittest discover -s tests -v
python research/benchmark.py baseline
python research/benchmark.py export > cases.jsonl
python research/benchmark.py evaluate --predictions predictions.jsonl
```

The pilot generates 160 fictional cases (seed 2026, 20 per scenario). Labels are generated from the scenario construction, not from radar.py. The eight scenarios include missing rows, zero vs missing, duplicates, malformed rows, invalid quantities, exact matches and positive differences. No live commerce data or personal information is used. The local baseline was run successfully: 160/160 exact matches and zero uncorroborated quantity fields; all 14 unit tests passed. This result applies only to these intentionally simple synthetic cases, not real inventory or AI.

## Model experiment (not yet run)

Feed each exported case individually in a fresh context to the selected model. Keep the same instruction and input per condition. Record exact model ID, date, prompt version, token use, latency, and response without exposing gold labels. Do not tune on the final evaluation set. The public pilot is development data, not a blind test.

Prompt v1:

> Reconcile the specified SKU using the two CSV inputs. Preserve case and leading zeros. Trim SKU whitespace and normalize Unicode NFC. If a row for the SKU is malformed, duplicated, or has an invalid quantity (not a nonnegative whole number <= 1000000000000), set status to review and all three numeric fields to null. Missing is not zero: use null for an absent row. If both are present, difference = counted minus expected. Status options: matched, difference, missing_expected, missing_counted, review. Return only one JSON object with keys id, status, expected, counted, difference. Copy the given id exactly. Do not infer missing quantities.

Save one JSON object per line in predictions.jsonl. Missing, incorrectly typed and non-exact predictions fail exact accuracy. The scorer counts wrong numeric fields (including invented values for null ground truth); these are measured errors relative to synthetic gold labels, not proof of model intent or hallucination in every context.

Compare (A) deterministic radar, (B) model-only, and later (C) model extraction followed by deterministic verification and abstention. Condition C requires separate implementation before evaluation. No model scores have been generated.

## Six-month proposed research roadmap

1. Month 1: formalize threat/error taxonomy, pilot, and fixed evaluation protocol.
2. Month 2: build a larger dataset with independently reviewed labels, mixed languages, OCR-like corruption and heterogeneous schemas; reserve an unseen test split.
3. Month 3: implement evidence extraction and deterministic verification; log failures and abstentions.
4. Month 4: run paired comparisons using fixed model versions across split and corruption levels. Track cost, time and review load.
5. Month 5: analyze exact-match accuracy, unsupported quantities, abstention rate, latency and cost; report paired bootstrap intervals by independent source document, not individual correlated rows.
6. Month 6: publish reproducible scripts, permissible synthetic benchmark, limitations and a technical report.

Potential utility: reduce unsupported quantities in small-business inventory reconciliation and create a transparent benchmark for evidence-grounded structured data extraction. Generalization, scientific novelty and real-world effectiveness remain unproven.

## Limitations and resources

The present scenario generator uses simple templates, predictable IDs and a single target SKU; the deterministic baseline has a ceiling on this task. Its perfect pilot result does not establish broad validity. No Claude invocation, academic approval, or external research partner has been verified. A further compute request should be based on measured usage per case, number of conditions/repetitions, current prices and a reserve; do not request the maximum by default. Initial pilot is free to reproduce offline.
