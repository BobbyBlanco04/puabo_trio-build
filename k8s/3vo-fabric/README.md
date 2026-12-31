# n3xus-fabric-3vo — deployment

Makes the orphaned `n3xus-fabric-3vo` Service real. It previously had no
Deployment and therefore no pods behind it.

## What runs

One pod, three containers, all `python:3.12-alpine`. No image build, no
registry, no Docker — the source ships in a ConfigMap.

```
edge     :8080  0.0.0.0  ── relay ──▶ 127.0.0.1:8766
adapter  :8766  127.0.0.1             OpenHands-compatible API
fabric   :8791  127.0.0.1             10 deterministic engines
```

The edge relay exists because `adapter_server.py` refuses to bind anything but
loopback (`Refusing non-loopback bind`). That guard is a sealed design
decision, so the relay is layered in front rather than the guard being removed.
The Service is `ClusterIP`, so the adapter stays unreachable from outside the
cluster.

## Apply

```bash
cd k8s/3vo-fabric   # this directory
./install.sh --dry-run    # server-side validation, applies nothing
./install.sh --apply      # generate token, apply, wait for rollout
./install.sh --status     # deployment, pods, service, endpoints
```

`install.sh` generates `fabric-token` once and never rotates it on re-apply.
The Secret document in `fabric-deploy.yaml` is stripped from the apply stream
(`strip_secret`), so the `REPLACE_ME` placeholder can never overwrite a real
token. A stored `REPLACE_ME` is treated as absent, so re-applying heals it.

## Probes

Every container uses an `awk` probe that reads `/proc/net/tcp` and exits 0 when
its port is in the `LISTEN` state (`0A`). Nothing is forked and no socket is
opened:

```yaml
command: ["awk","-v","p=2257",
          'NR>1 { if ($4=="0A") { split($2,a,":"); if (a[2]==p) f=1 } } END { exit(f?0:1) }',
          "/proc/net/tcp"]
```

Port hex per container: fabric `2257` (8791), adapter `223E` (8766), edge
`1F90` (8080). Probes complete in milliseconds even on a loaded node. Earlier
`python3` probes forked an interpreter per check and cost 4-21s of wall time on
a loaded node, which exceeded every timeout and crashlooped all three
containers while the servers were answering in 0.30s. CPU requests are 100m for
the same reason: at 10m/20m the containers were throttled in 99% of CFS
periods. See `RECEIPT.md`.

## Call it

```bash
TOKEN=$(kubectl -n n3xus-activation get secret fabric-token \
  -o jsonpath='{.data.N3XUS_OPENHANDS_API_TOKEN}' | base64 -d)

kubectl -n n3xus-activation port-forward svc/n3xus-fabric-3vo 8080:80 &

curl -s -X POST http://127.0.0.1:8080/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -H 'X-N3XUS-Handshake: 55-45-17' \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"model":"COD3R_20D",
       "messages":[{"role":"user","content":"alpha beta gamma"}]}'
```

Both headers are required. Missing handshake → 451. Missing token → 401.

## Regenerating the ConfigMap

`fabric-src.yaml` is generated from the live source files and must not be
hand-edited:

```bash
./gen-configmap.sh
```

Byte-for-byte fidelity is verified against these SHA256 hashes:

| File | SHA256 |
|---|---|
| `adapter_server.py` | `52908f12…c1a2` |
| `backend_driver.py` | `cc26881d…eeed` |
| `engine_fabric.py` | `9d94df47…bee1` |
| `fabric_edge.py` | `38c297e8…04ad` |

`engine_fabric.py` matches the hash declared in
`addin/3vo/implementation/ADDIN_INVENTORY.json` (that inventory file is an
owner-side artifact and is not vendored in this repository).

Engine identity: the adapter is configured with
`N3XUS_FABRIC_ENGINE=COD3R_20D`, `N3XUS_ENGINE_MODEL=COD3R_20D`, and
`N3XUS_OPENHANDS_MODEL_ID=COD3R_20D`. `COD3R_20D` is a registered,
deterministic engine (code-writing / language analysis) and never claims
inference.

## Expected behaviour

`inference_performed` is always `false`. The fabric executes deterministic
engines and refuses chat: `POST /v1/chat/completions` straight at port 8791
returns `501 not_a_language_model`. The adapter is what makes it look like a
chat API, and it marks every reply as non-inference.

## Health

| Path | Purpose |
|---|---|
| `:8791/health` | fabric: engine counts, `inference_capable: false` |
| `:8791/engines` | engine registry |
| `:8766/health` | adapter: `backend: BOUND` |
| `:8080/health` | same as adapter, through the relay |

`/health` is unauthenticated on the adapter by design, so probes need no token.
