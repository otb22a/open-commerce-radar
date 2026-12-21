# Follow-up evaluation protocol

Draft dated 2026-12-21. No model results are claimed. The public 160-case pilot is development data, not a blind test.

## Design
Compare deterministic, model-only and hybrid evidence verification on identical inputs. Expand to negative differences, unrelated SKUs, Unicode normalization, multilingual headers, ambiguous quantities and OCR-like corruption. Freeze rules before evaluation. Reserve independently reviewed holdout cases; a different seed alone does not establish generalization.

## Metrics
Report exact-match accuracy, unsupported numeric output rate, valid response rate, correct and incorrect abstention, latency, token usage and cost. Missing or invalid predictions fail exact accuracy. Report per-scenario denominators and paired differences with uncertainty grouped by independent source document.

## Controls
Record model ID, prompt version, settings, retries and failures. Never expose gold labels to the model or hybrid verifier. Compare methods on equivalent input formats and disclose unsupported formats. Publish negative results and limitations.

## Milestones (proposed)
1. Reproduce baseline and unit tests.
2. Expand independently labeled edge cases.
3. Implement evidence-aware evaluation and prediction ingestion.
4. Run feasibility experiments only with authorized zero-incremental-cost access; otherwise mark model evaluation pending.

## Resources
Measure actual token usage before extrapolating costs. The requested credit amount is not a measured estimate. No paid calls are authorized by this protocol.
