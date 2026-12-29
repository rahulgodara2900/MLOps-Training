"""Offline inference replica planner. Never connects to a cluster."""
import argparse
import json
from math import ceil, isfinite
import unittest


def plan(rate, service, backlog, deadline, utilization, available, maximum, reserve):
    """Plan steady demand plus queue clearance and optional failure headroom."""
    if any(not isfinite(x) for x in [rate, service, utilization, deadline]):
        raise ValueError('Inputs must be finite')
    if rate < 0 or service <= 0 or deadline <= 0 or not 0 < utilization <= 1:
        raise ValueError('Invalid rates, deadline or utilization')
    if any(type(x) is not int or x < 0 for x in [backlog, available, maximum, reserve]):
        raise ValueError('Queue, slots, limit and reserve must be nonnegative integers')
    demand = rate + backlog / deadline
    safe_rate = service * utilization
    serving = ceil(demand / safe_rate)
    desired = serving + reserve if serving else 0
    feasible = min(desired, available, maximum)
    net = max(0, feasible - reserve) * safe_rate - rate
    drain = 0 if not backlog else round(backlog / net, 2) if net > 0 else None
    return dict(required=desired, schedulable=feasible, missing=desired - feasible,
                queue_clear_seconds_after_failures=drain,
                meets_target=feasible >= desired,
                constraints=[k for k, v in [('slots', available), ('quota', maximum)] if v < desired])


class PlannerTests(unittest.TestCase):
    def test_boundary(self):
        self.assertEqual(plan(8, 10, 0, 30, .8, 3, 3, 1)['required'], 2)

    def test_no_net_capacity(self):
        p = plan(8, 10, 10, 10, .8, 2, 5, 1)
        self.assertIsNone(p['queue_clear_seconds_after_failures'])
        self.assertEqual(p['constraints'], ['slots'])

    def test_idle(self):
        self.assertEqual(plan(0, 5, 0, 10, .7, 10, 8, 1)['required'], 0)

    def test_caps(self):
        p = plan(10, 5, 50, 10, 1, 3, 2, 1)
        self.assertEqual(p['missing'], 2)
        self.assertFalse(p['meets_target'])

    def test_invalid(self):
        with self.assertRaises(ValueError):
            plan(10, 0, 0, 1, 1, 1, 2, 0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key, value in dict(rate=12., service=5., backlog=120, deadline=30.,
                           utilization=.8, available=4, maximum=8, reserve=1).items():
        parser.add_argument('--' + key, type=type(value), default=value)
    print(json.dumps(plan(**vars(parser.parse_args())), indent=2))
