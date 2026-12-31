# Deployment receipt — n3xus-fabric-3vo

Status vocabulary follows `RECONCILIATION_WORKFLOW.md`. Owner-host results are
labeled as owner-attested; sandbox results are labeled separately.

## Status

| Gate | Status | Evidence |
|---|---|---|
| `IMPLEMENTATION_COMPLETE` | yes | This directory |
| `TESTED` | yes | Sandbox harness below |
| `DEPLOYED` | yes | Owner host, `kubectl apply` via `install.sh --apply` |
| `LIVE_VERIFIED` | yes | Owner host, in-cluster `200` with `backend: BOUND` |
| `SEALED` | no | Not claimed |

Live verification is an owner-attested terminal transcript, not an independent
audit. The Service was orphaned (no selector, no endpoints) before this work.

## The fault, and why it was not the obvious cause

Three containers crashlooped for ~20 minutes while every server answered
`GET /health 200`. Measured on the owner host, inside each container's cgroup:

| container | probe wall time (5 runs) | `http.client` | `nr_throttled / nr_periods` |
|---|---|---|---|
| fabric | 9.00 / 8.31 / 7.70 / 4.60 / 8.01 s | 200 in 0.30 s | 577 / 583 |
| adapter | 3.31 / 6.69 / 3.22 / 8.38 / 8.71 s | 200 in 0.10 s | 896 / 944 |
| edge | 20.50 / 15.20 / 21.01 / 14.30 / 16.20 s | 200 in 0.81 s | 1278 / 1291 |

The HTTP request completed in under a second; the probe took 4-21s. The gap is
the fork: each exec probe started a fresh `python3` (≈50ms of CPU), and the
containers requested 10m/20m CPU — 1-2% of a core. CFS weight is proportional
to requests, so on a node running 22 pods the fork was starved. 99% of CFS
periods were throttled.

Timeout was never the disease. Raising `timeoutSeconds` from 1 to 5 only
changed `timed out after 1s` to `timed out after 5s`.

## Fix

1. Probes use BusyBox `wget` (0.01s, no fork) with a `python3` fallback.
2. CPU requests raised to 100m so the cgroup is not throttled.
3. `timeoutSeconds: 20`, `failureThreshold: 6`, `initialDelaySeconds: 45` so a
   slow probe on a loaded node cannot kill a healthy container.

## Sandbox verification

- Probe command from the shipped manifest: `rc=0` in 0.01s against a live
  server; `rc=1` in 0.07s against a dead port, no traceback.
- Apply stream via a recording fake `kubectl`: `kind: Deployment` and
  `kind: Service` only, zero `REPLACE_ME`.
- Clean `$HOME`, fetch from published URL, digests match, `install.sh` arrives
  executable.
- `install.sh` from this directory: rollout complete, endpoints resolved.

## Not verified here

The node-level numbers above come from the owner host. They are not
reproducible in the build sandbox, which has a different kernel and no CFS
contention. If the containers crashloop again, `nr_throttled` in
`/sys/fs/cgroup/cpu.stat` distinguishes throttling from an application fault.

## Addendum (additive) — probe implementation as shipped

The incident above and its `wget` fix record the history of the fault. The
manifest that actually ships (`fabric-deploy.yaml`) now uses an `awk` probe
against `/proc/net/tcp`: it exits 0 when the container's own port is in the
`LISTEN` state (`0A`). This supersedes the `wget` step, keeps the same intent
(no interpreter fork per check), and additionally needs no network socket. The
port hex values are fabric `2257` (8791), adapter `223E` (8766), edge `1F90`
(8080). See `README.md#probes`.

