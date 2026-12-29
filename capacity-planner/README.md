# Inference capacity planner

Can an inference service absorb a queue and survive one replica failure? This offline Python exercise compares the required replicas with available placement slots and a quota. It makes no cluster changes.

## Reproduce the scenario

Run from this folder with Python 3.10+ and the standard library.

```sh
python plan.py
python plan.py --available 5
python plan.py --available 5 --maximum 4
python -m unittest -v plan
```

The synthetic workload receives 12 requests/s. A replica serves 5 requests/s at saturation. At 80% target utilization, each contributes 4 requests/s. A queue of 120 must clear in 30 seconds, so the service needs another 4 requests/s.

1. Divide total demand (16 requests/s) by usable replica throughput (4). Round up to four serving replicas.
2. Add one failure reserve. The target is five replicas.
3. Limit placement by both available slots and the maximum replica quota. After losing one of four replicas the remaining three only match new arrivals. The queue cannot drain. The JSON output represents this as null.
4. With five available slots and sufficient quota, losing one replica still leaves 4 requests/s for backlog recovery. The queue clears in 30 seconds.

## Operational use

Set `--rate` and `--service` in requests/s, `--backlog` in requests, `--deadline` in seconds, and `--utilization` as a fraction. Use `--available` for total eligible slots including existing pods, `--maximum` for the quota and `--reserve` for tolerated replica losses. Zero demand scales to zero.

Before using these estimates, measure service rate with a representative token mix. Check pending pod events, resource requests, device availability and topology constraints. If quota binds, adding nodes alone cannot resolve the shortfall.

The model assumes identical warm replicas and constant arrivals. It omits startup delay, shared bottlenecks, placement fragmentation and correlated failures. A slot represents a complete replica placement, which may require multiple GPUs.

AI-assisted portfolio exercise. All numbers are synthetic. This is a planning model, not a live Kubernetes controller.
