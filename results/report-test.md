# Results: test split

Model: sarvam / sarvam-105b. Frozen configuration: yes. Scenarios: 5.

## RQ1: accuracy by configuration

| Config | What it is | n | Joint acc | 95% CI low | 95% CI high | Service | Category | Top-3 | Answered | Acc. when answered |
|---|---|---|---|---|---|---|---|---|---|---|
| C0 | single agent | 15 | 86.7% | 75.0% | 100.0% | 100.0% | 86.7% | 86.7% | 100.0% | 86.7% |
| C0-SC | single agent, majority of 3 runs | 5 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 80.0% | 100.0% | 100.0% |
| C1 | single agent + guardrails | 5 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| C2 | full multi-agent system | 15 | 53.3% | 16.7% | 66.7% | 100.0% | 53.3% | 60.0% | 40.0% | 66.7% |
| A1 | C2 without critic | 5 | 60.0% | 0.0% | 100.0% | 100.0% | 60.0% | 80.0% | 0.0% | n/a |
| A2 | C2 structural checks only | 5 | 60.0% | 0.0% | 100.0% | 100.0% | 60.0% | 60.0% | 40.0% | 100.0% |
| A3 | C2 without validation | 5 | 20.0% | 0.0% | 42.9% | 80.0% | 20.0% | 40.0% | 60.0% | 33.3% |
| A4 | C2 without runbook search | 5 | 80.0% | 57.1% | 100.0% | 100.0% | 80.0% | 80.0% | 20.0% | 100.0% |
| A5 | C2 without gate | 5 | 80.0% | 25.0% | 100.0% | 100.0% | 80.0% | 80.0% | 100.0% | 80.0% |
| A6 | C2 with specialists merged | 5 | 20.0% | 0.0% | 42.9% | 100.0% | 20.0% | 20.0% | 40.0% | 50.0% |


Paired comparisons (same scenarios and run index; McNemar exact test; CI resamples families):

| A | B | Pairs | Acc A | Acc B | B - A | CI low | CI high | Only A right | Only B right | p |
|---|---|---|---|---|---|---|---|---|---|---|
| C0 | C2 | 15 | 86.7% | 53.3% | -33.3% | -58.3% | -19.0% | 5 | 0 | 0.0625 |
| C0-SC | C2 | 5 | 100.0% | 60.0% | -40.0% | -75.0% | 0.0% | 2 | 0 | 0.5000 |
| C1 | C2 | 5 | 100.0% | 60.0% | -40.0% | -75.0% | 0.0% | 2 | 0 | 0.5000 |
| C2 | A1 | 5 | 60.0% | 60.0% | 0.0% | -75.0% | 42.9% | 1 | 1 | 1.0000 |
| C2 | A2 | 5 | 60.0% | 60.0% | 0.0% | -75.0% | 42.9% | 1 | 1 | 1.0000 |
| C2 | A3 | 5 | 60.0% | 20.0% | -40.0% | -100.0% | 0.0% | 2 | 0 | 0.5000 |
| C2 | A4 | 5 | 60.0% | 80.0% | 20.0% | 0.0% | 75.0% | 1 | 2 | 1.0000 |
| C2 | A5 | 5 | 60.0% | 80.0% | 20.0% | -50.0% | 75.0% | 1 | 2 | 1.0000 |
| C2 | A6 | 5 | 60.0% | 20.0% | -40.0% | -100.0% | 0.0% | 2 | 0 | 0.5000 |


## RQ2: evidence quality

| Config | Evidence precision | Evidence recall |
|---|---|---|
| C0 | 19.8% | 100.0% |
| C0-SC | 19.7% | 100.0% |
| C1 | 24.7% | 100.0% |
| C2 | 29.4% | 33.3% |
| A1 | 6.2% | 20.0% |
| A2 | 36.7% | 60.0% |
| A3 | 17.4% | 60.0% |
| A4 | 40.0% | 40.0% |
| A5 | 8.3% | 20.0% |
| A6 | 5.0% | 20.0% |


## RQ3: confidence signals on C2

| Signal | AURC (lower better) | Accuracy at 80% coverage | ECE | Brier |
|---|---|---|---|---|
| stated confidence | 0.2277 | 66.7% | 0.2827 | 0.2750 |
| self-consistency | 0.2568 | 58.3% | 0.4222 | 0.4370 |
| evidence margin | 0.3610 | 58.3% | n/a | n/a |
| calibrated combination | 0.3677 | 58.3% | 0.2595 | 0.2297 |
| random order (reference) | 0.4667 | 53.3% | n/a | n/a |
| oracle (reference) | 0.1465 | n/a | n/a | n/a |


Reliability of the calibrated signal (mean predicted, observed accuracy, n): 0.12/0.00/2; 0.57/1.00/3; 0.74/0.50/10

## Cost

| Config | Tokens/inv. | Seconds/inv. | Cost/inv. | Currency | Cost/correct | Hit a cap |
|---|---|---|---|---|---|---|
| C0 | 29,282 | 9.86 | 0.3825 | INR | 0.4414 | 0 |
| C0-SC | 87,846 | 29.59 | 1.1476 | INR | 1.1476 | 0 |
| C1 | 40,011 | 13.03 | 0.5411 | INR | 0.5411 | 0 |
| C2 | 54,174 | 26.48 | 0.7565 | INR | 1.4185 | 0 |
| A1 | 36,876 | 18.06 | 0.5085 | INR | 0.8474 | 0 |
| A2 | 52,446 | 21.87 | 0.7384 | INR | 1.2307 | 0 |
| A3 | 49,857 | 18.68 | 0.7072 | INR | 3.5359 | 0 |
| A4 | 50,469 | 24.74 | 0.7013 | INR | 0.8766 | 0 |
| A5 | 56,335 | 26.99 | 0.7778 | INR | 0.9722 | 0 |
| A6 | 60,886 | 23.39 | 0.8438 | INR | 4.2188 | 0 |


## By fault (correct / total)

| fault | C0 | C2 |
|---|---|---|
| expired_credential | 13/15 | 8/15 |


## By difficulty (correct / total)

| difficulty | C0 | C2 |
|---|---|---|
| easy | 5/6 | 4/6 |
| hard | 2/3 | 0/3 |
| medium | 6/6 | 4/6 |


## Unseen faults (correct / total)

| held_out_fault | C0 | C2 |
|---|---|---|
| True | 13/15 | 8/15 |


![fig_accuracy_test.png](fig_accuracy_test.png)
![fig_risk_coverage_test.png](fig_risk_coverage_test.png)

## Limitations

- Small sample: with 60 test scenarios, intervals are wide; differences inside the CI are not claimed.
- Simulated telemetry is cleaner than production; results are likely an upper bound.
- One model family per run; results may differ for others.
