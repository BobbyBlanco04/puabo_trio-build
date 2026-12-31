# Launch Record — 3VO:GRAND:CASINO:3S (2027-01-01)

Launch: **3VO:GRAND:CASINO:3S** · Target: **2027-01-01** (time and timezone: OWNER to confirm; assume 00:00 UTC until confirmed)
Platform identity: `PUABO:TRIO:3VO` (Three Vision One) · Protocol `N3XUS-MACHINE-WEB-V22.0` · Handshake `55-45-17`
Repo: `BobbyBlanco04/puabo_trio-build` · Branch: `main`

This record adds the **n3xus-fabric-3vo** virtual-fabric infrastructure and its
**Merkle ingress (F5 resolved, Option 1)** to the 2027-01-01 launch, with go/no-go
gates, cutover, verification and rollback. Casino-specific business content
(games, ledger, jackpots, RTP) is **owner-provided** and is not asserted here;
this record only owns the fabric/ingress/infra slice.

## 1. In scope for this record

| Component | Source | Status |
|---|---|---|
| `n3xus-fabric-3vo` pod (edge/adapter/fabric, 3 containers) | `k8s/3vo-fabric/` | TESTED (sandbox) |
| Build reproducibility (`gen-configmap.sh` byte-for-byte) | `k8s/3vo-fabric/` | TESTED (sandbox) |
| **COD3R_20D** engine identity (code-writing/language, deterministic) | `engine_fabric.py`, `fabric-deploy.yaml`, `stack.json` | TESTED (sandbox) |
| Merkle Ingress, **Option 1** (`n3xus-activation` → `n3xus-fabric-3vo`) | `puabo_deploy_artifacts/puabo-ingress-merkle.yaml` | MANIFEST READY |
| Traefik StripPrefix middleware for `/fabric` | `puabo_deploy_artifacts/fabric-strip-middleware.yaml` | MANIFEST READY |
| Merkle TLS binding (`puabo-trio-tls` in `n3xus-activation`) | `PUABO_TRIO_TLS.md`, `wait_and_patch_merkle.sh` | MANIFEST READY |
| Runtime contract (451/401/200, `inference_performed:false`) | vendored sources | TESTED (sandbox) |

Out of scope here (owner-provided / other tracks): the 13 ultra services,
casino games and paytables, DSWF-RWA ledger, chain/token economics, v:M3D slots,
Card 7. See `puabo-trio-3vo.stack.json` and the owner launch spec.

## 2. F5 decision record (Ingress topology)

| Option | Description | Verdict |
|---|---|---|
| **1** | Move the Ingress into `n3xus-activation` and target `n3xus-fabric-3vo:80` | **CHOSEN** |
| 2 | Keep the Ingress in `default` and add a `default`-namespace Service fronting the fabric | Rejected |

Why Option 1: a Kubernetes Ingress backend must be in the same namespace as the
Ingress, so `default` cannot target `n3xus-fabric-3vo` in `n3xus-activation`.
Option 2 would require an ExternalName/manual-Endpoints Service, which Traefik
does not reliably support as an Ingress backend. Co-locating Ingress, Service and
TLS secret in `n3xus-activation` is the standard, version-safe topology.

Two corrections ship with this decision:
1. **Namespace/backend:** Ingress namespace `default` → `n3xus-activation`; backend
   `fabric-addin-service` → `n3xus-fabric-3vo:80`.
2. **Path prefix:** Traefik does not strip the Ingress prefix, so
   `fabric-strip-middleware.yaml` (Traefik `StripPrefix`, prefix `/fabric`)
   rewrites `/fabric/*` → `/*`. Without it `/fabric/health` returns 404.
   The TLS secret must also live in `n3xus-activation` (watcher default updated).

## 3. URLs

| Purpose | URL |
|---|---|
| Repository | https://github.com/BobbyBlanco04/puabo_trio-build |
| Production host | `puabo.trio.3vo` → `/fabric` |
| Local host | `puabo.trio` → `/fabric` |
| Fabric health (prod) | `https://puabo.trio.3vo/fabric/health` |
| Fabric chat (prod) | `https://puabo.trio.3vo/fabric/v1/chat/completions` |
| Manifest base (live, sandbox) | `https://work-1-ejigpdholkmyyjmt.prod-runtime.all-hands.dev` |
| Docs base (live, sandbox) | `https://work-2-ejigpdholkmyyjmt.prod-runtime.all-hands.dev` |

## 4. Go / No-Go gates (all must be GO at T-0)

| # | Gate | Expected | Owner |
|---|---|---|---|
| G1 | `gen-configmap.sh` reproduces ConfigMap | byte-identical | Infra |
| G2 | Vendored SHA256 match README | 4/4 | Infra |
| G3 | `get-fabric.sh --check` | `CHECK OK. Nothing applied.` | Infra |
| G4 | `install.sh --dry-run` | `DRY RUN OK.` | Infra |
| G5 | `install.sh --apply` | `rollout complete`, endpoints present | Infra |
| G6 | `/fabric/health` via ingress | `backend: BOUND` | Infra |
| G7 | Gate 451 / 401 / 200 | as specified | QA |
| G8 | direct `:8791/v1/chat/completions` | `501 not_a_language_model` | QA |
| G9 | TLS cert for `puabo.trio.3vo` | Merkle secret bound in `n3xus-activation` | Infra/Security |
| G10 | Rollback rehearsed | Step 7 completes | Infra |
| G11 | Chat with model `COD3R_20D` | `200`, `inference_performed:false` | QA |

Any gate not GO at T-0 → hold the fabric slice (it is independent of casino
tracks; a fabric hold does not block unrelated owner-approved components).

## 5. T-minus timeline

| When | Action |
|---|---|
| T-14d | Freeze `main`; run G1–G4 on a clean clone; confirm Traefik Middleware CRD version |
| T-7d | Staging apply: G5–G8 in a non-production namespace; record receipts + hashes |
| T-1d | Confirm Merkle TLS issuance target namespace = `n3xus-activation`; rehearse rollback |
| T-0 | Production cutover (Step 6) then run G5–G9; capture evidence |
| T+1h | Re-check `/fabric/health`, error rate, `nr_throttled` |
| T+24h | Seal launch-slice receipt; keep raw outputs |

## 6. Cutover sequence (production)

```bash
# namespace
kubectl create namespace n3xus-activation --dry-run=client -o yaml | kubectl apply -f -

# fabric
cd k8s/3vo-fabric && ./install.sh --dry-run && ./install.sh --apply && ./install.sh --status

# ingress (validate, then middleware BEFORE ingress)
cd ../..
kubectl apply --dry-run=server -f puabo_deploy_artifacts/fabric-strip-middleware.yaml
kubectl apply --dry-run=server -f puabo_deploy_artifacts/puabo-ingress-merkle.yaml
kubectl apply -f puabo_deploy_artifacts/fabric-strip-middleware.yaml
kubectl apply -f puabo_deploy_artifacts/puabo-ingress-merkle.yaml

# TLS
TARGET_HOST=puabo.trio.3vo ./puabo_deploy_artifacts/wait_and_patch_merkle.sh
```

If the Middleware CRD is `traefik.containo.us/v1alpha1` (older Traefik), switch
the apiVersion in `fabric-strip-middleware.yaml` before applying. Verify with
`kubectl api-resources --api-group=traefik.io`.

## 7. Rollback

```bash
kubectl -n n3xus-activation delete deploy n3xus-fabric-3vo svc n3xus-fabric-3vo cm fabric-src
kubectl -n n3xus-activation delete secret fabric-token
kubectl -n n3xus-activation delete middleware fabric-strip
kubectl -n n3xus-activation delete ingress puabo-trio-ingress
# revert a TLS patch if it was applied to an older ingress:
kubectl patch ingress puabo-trio-ingress -n n3xus-activation --type='json' -p='[{"op":"remove","path":"/spec/tls"}]'
```
Rollback of the fabric slice does not touch casino ledger or other tracks.

## 8. Status (evidence-linked)

| Gate | Status | Basis |
|---|---|---|
| Implementation | `IMPLEMENTATION_COMPLETE` | repository |
| Sandbox test | `TESTED` | audit + handoff runs |
| Production deploy | `NOT_STARTED` | awaiting T-0 |
| Live verification | `NOT_VERIFIED` | awaiting cluster |
| Seal | `NOT_STARTED` | after T+24h receipt |

## 9. Protected — do not touch in this launch slice

- Card 7 (no arming/dispatch without separate owner authorization).
- DSWF-RWA ledger (no mutation; live snapshot is a separate evidence task).
- v:M3D slots, Q-AXIS/image/WASM/crypto (no replacement).
- No Docker/PM2; no ACME/Let's Encrypt; no `localhost` as a live endpoint.
- No blind `kubectl apply` of `puabo-ingress-certmanager.yaml` (legacy ACME).

## 10. Sign-off

| Role | Name | Date | Signature |
|---|---|---|---|
| Platform owner | OWNER | | |
| Infra lead | | | |
| QA | | | |
| Security/TLS | | | |

Evidence (commands, raw outputs, timestamps, exit codes, SHA256) is retained with
the existing receipts; `RECEIPT.md` history is not overwritten.
