# Streaming inference lab

**Which batch would you choose if 95% of requests must receive a first token within 80 ms?**

Run with Python 3.10+ from this folder. No packages, credentials or accelerator required.

```sh
python lab.py
python lab.py --budget 100
python -m unittest -v lab
```

## Read the experiment

The simulation sends 96 requests in full waves, each generating 32 tokens. A wave starts after the previous wave finishes. For a batch of B requests, the first token takes 45 + 3B milliseconds. Each additional token takes 5 + 0.7B milliseconds. These are illustrative assumptions, not measurements of a real serving engine.

| Batch | p95 first token (ms) | Output tokens/s | Requests above 80 ms |
|---:|---:|---:|---:|
| 1 | 48 | 142.41 | 0 |
| 4 | 57 | 428.38 | 0 |
| 8 | 69 | 643.86 | 0 |
| 16 | 93 | 860.22 | 96 |
| 32 | 141 | 1033.93 | 96 |

Batch 8 gives the highest throughput among the tested sizes that pass. Raising the budget to 100 ms admits batch 16. Ask a learner why batch 32 can deliver more total tokens while each user waits longer between tokens.

## Bring a trace

Save the following as trace.jsonl and run `python lab.py --trace trace.jsonl`. Use milliseconds from one shared clock. Record request submission, first token, last token and generated token count. Keep prompts and user details out of the trace.

```json
{"start":0,"first":50,"end":100,"tokens":6}
{"start":10,"first":110,"end":190,"tokens":5}
```

Expect a nearest-rank p95 of 100 ms and throughput of 11 / 0.19 = 57.89 tokens/s. Overlapping requests share elapsed time. Mean step latency averages per-request estimates, excluding single-token requests. A real comparison needs repeated runs and representative arrival patterns, prompt lengths, cache state and queueing.

AI-assisted educational project using synthetic data. No customer traces or GPU benchmark results.
