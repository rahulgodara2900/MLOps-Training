"""Compare streaming latency with aggregate throughput using synthetic requests."""
import argparse
import json
from math import ceil, isfinite
from statistics import mean
import unittest


def synthetic(batch, count=96):
    """A full wave pays a fixed startup cost plus per-request compute."""
    start = 0
    for i in range(0, count, batch):
        n = min(count - i, batch)
        first, step = 45 + n * 3, 5 + n * 0.7
        duration = first + 31 * step
        for _ in range(n):
            yield dict(start=start, first=start + first, end=start + duration, tokens=32)
        start += duration


def summarize(rows, budget):
    """Timestamps are milliseconds from one shared monotonic clock."""
    waits, steps = [], []
    if not rows or not isfinite(budget) or budget <= 0:
        raise ValueError("Provide requests and a positive latency budget")
    for row in rows:
        a, b, c, n = (row[k] for k in ('start', 'first', 'end', 'tokens'))
        if not (all(map(isfinite, (a, b, c))) and 0 <= a <= b <= c
                and type(n) is int and n > 0):
            raise ValueError("Invalid timestamps or output token count")
        waits.append(round(b - a, 6))
        if n > 1:
            steps.append((c - b) / (n - 1))
    elapsed = max(r['end'] for r in rows) - min(r['start'] for r in rows)
    if elapsed <= 0:
        raise ValueError("Trace has no elapsed time")
    return dict(requests=len(rows), p95_first_ms=sorted(waits)[ceil(.95 * len(rows)) - 1],
                mean_step_ms=round(mean(steps), 2) if steps else None,
                tokens_per_second=round(1000 * sum(r['tokens'] for r in rows) / elapsed, 2),
                late=sum(t > budget for t in waits))


class MetricsTests(unittest.TestCase):
    def test_overlap(self):
        r = summarize(list(synthetic(2, 2)), 51)
        self.assertEqual(r['late'], 0)
        self.assertAlmostEqual(r['tokens_per_second'], 64000 / (51 + 31 * 6.4), places=2)

    def test_single_token(self):
        r = summarize([dict(start=0, first=5, end=5, tokens=1)], 4)
        self.assertIsNone(r['mean_step_ms'])
        self.assertEqual(r['late'], 1)

    def test_out_of_order(self):
        with self.assertRaises(ValueError):
            summarize([dict(start=4, first=3, end=5, tokens=1)], 10)

    def test_tail(self):
        rows = [dict(start=0, first=i, end=25, tokens=2) for i in range(1, 21)]
        self.assertEqual(summarize(rows, 10)['p95_first_ms'], 19)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--budget', type=float, default=80)
    parser.add_argument('--trace', type=argparse.FileType('r'), help='Local JSON lines file')
    args = parser.parse_args()
    if args.trace:
        print(json.dumps(summarize([json.loads(x) for x in args.trace if x.strip()], args.budget)))
    else:
        for size in [1, 4, 8, 16, 32]:
            print('batch', size, json.dumps(summarize(list(synthetic(size)), args.budget)))
