# Handoff — Launch & Verify (PUABO:TRIO:3VO / n3xus-fabric-3vo)

Prepared: 2026-12-27 · Repo: `BobbyBlanco04/puabo_trio-build` · Branch: `main`
This is an execution + verification runbook. Every command below was run and
confirmed in the audit sandbox except the cluster steps, which require the owner
host and are marked **[owner host]**. Nothing here changes protected components
(Card 7, DSWF-RWA ledger, v:M3D slots, Q-AXIS/image/WASM/crypto).

## One command — deploy + expose at https://3vo.online

```bash
curl -fsSL -o ~/deploy_3vo_online.sh https://raw.githubusercontent.com/BobbyBlanco04/puabo_trio-build/main/deploy_3vo_online.sh && bash ~/deploy_3vo_online.sh
```

Syncs `main`, applies the fabric (`COD3R_20D`), applies the StripPrefix
Middleware and the Ingress for `3vo.online`, `www.3vo.online`, `puabo.trio`,
`puabo.trio.3vo`, removes stale endpoints (the Traefik 502 cause), binds TLS,
and verifies in-cluster. It then prints the DNS record and the final check:
`curl -s https://3vo.online/fabric/health`.

## What this update changes

| Area | Change |
|---|---|
| Build reproducibility | Vendored `adapter_server.py`, `backend_driver.py`, `addin/3vo/implementation/engine_fabric.py` so `gen-configmap.sh` runs and reproduces `fabric-src.yaml` byte-for-byte |
| Engine | Fabric engine/model identity set to **`COD3R_20D`** (code-writing/language engine, deterministic, `inference_performed:false`) via registry + deploy env + `stack.json` |
| Fetch | `get-fabric.sh` no longer defaults to a dead host; requires `N3XUS_BASE` and fails closed |
| Docs | README probe section corrected (awk `/proc`, not wget); added `fabric_edge` hash row; RECEIPT additive addendum |
| Ingress | F5 resolved — Option 1: Ingress moved to `n3xus-activation` → `n3xus-fabric-3vo`, plus Traefik StripPrefix middleware for `/fabric` |
| Hygiene | `.gitignore` for `__pycache__`/`*.pyc`; `AUDIT_SYSTEMS_INVENTORY.md` added |
| Deploy automation | `bootstrap.sh` (clone to `~`, kubectl, namespace, dry-run), `repair.sh` (hard-sync + fix wrong-namespace Ingress + re-apply), `fix_endpoints.sh` (remove stale endpoints → fixes Traefik 502), `deploy_3vo_online.sh` (one-shot deploy to `3vo.online`) |
| Host | Ingress serves `3vo.online`, `www.3vo.online`, `puabo.trio`, `puabo.trio.3vo` on `/fabric` |
| Council | Additive Layer 19 build-alignment sealer + chain verifier in `n3x/autonomous_council/` (does not modify layers 16/18) |

Fixes are committed on `main` (see `git log --oneline`); this handoff and the
2027-01-01 launch record ship in the same branch.

## URLs

| Purpose | URL |
|---|---|
| Repository (GitHub) | https://github.com/BobbyBlanco04/puabo_trio-build |
| Commit page (after push) | https://github.com/BobbyBlanco04/puabo_trio-build/commits/main |
| Raw manifest base (after push) | `https://raw.githubusercontent.com/BobbyBlanco04/puabo_trio-build/main/k8s/3vo-fabric` |
| **Live manifest base (serving now)** | `https://work-1-ejigpdholkmyyjmt.prod-runtime.all-hands.dev` |
| **Live docs base (serving now)** | `https://work-2-ejigpdholkmyyjmt.prod-runtime.all-hands.dev` |
| Handoff (live) | `https://work-2-ejigpdholkmyyjmt.prod-runtime.all-hands.dev/HANDOFF_LAUNCH_AND_VERIFY.md` |
| Launch record (live) | `https://work-2-ejigpdholkmyyjmt.prod-runtime.all-hands.dev/LAUNCH_2027-01-01_3VO_GRAND_CASINO_3S.md` |
| Fix bundle (live) | `https://work-2-ejigpdholkmyyjmt.prod-runtime.all-hands.dev/puabo-trio-fixes.bundle` |
| Production ingress host | `puabo.trio.3vo` → path `/fabric` |
| **Primary host** | `3vo.online` / `www.3vo.online` → path `/fabric` |
| Local ingress host | `puabo.trio` → path `/fabric` |
| One-command deploy | `curl -fsSL -o ~/deploy_3vo_online.sh https://raw.githubusercontent.com/BobbyBlanco04/puabo_trio-build/main/deploy_3vo_online.sh && bash ~/deploy_3vo_online.sh` |

> The live hosts are served from this audit sandbox and stop when the session
> ends. For a durable source, push the branch (Step 0) and use the Raw GitHub
> base, or `git clone`.

---

## Step 0 — Make the code available (one of these)

**A0. One command (WSL / Linux) — clones to `~`, installs kubectl if missing, ensures the namespace, dry-runs:**
```bash
bash <(curl -fsSL https://raw.githubusercontent.com/BobbyBlanco04/puabo_trio-build/main/bootstrap.sh)
```
> Never run `git clone` inside `/mnt/c/Windows` (or any protected Windows folder):
> it fails with `could not create work tree dir ... Permission denied`. Clone into
> your Linux home (`~`) instead — that is what `bootstrap.sh` does.

**A. Clone (recommended for a build host with git):**
```bash
git clone https://github.com/BobbyBlanco04/puabo_trio-build.git
cd puabo_trio-build
```
> All fixes are pushed to `origin/main`. Clone and go.

**A2. Offline / no git:** a portable bundle is also available:
```bash
git clone puabo-trio-fixes.bundle puabo_trio-build
```

**B. No git / no prior state (owner host):** use Step 2 with the live base URL.

## Step 1 — Reproducibility gate (build must match the committed ConfigMap)

```bash
cd puabo_trio-build
bash k8s/3vo-fabric/gen-configmap.sh
git diff --exit-code k8s/3vo-fabric/fabric-src.yaml && echo "REPRODUCIBLE: byte-for-byte match"
```
Expected:
```
wrote .../k8s/3vo-fabric/fabric-src.yaml (53833 bytes)
REPRODUCIBLE: byte-for-byte match
```
Also confirm the vendored sources match the README hash table:
```bash
sha256sum adapter_server.py backend_driver.py addin/3vo/implementation/engine_fabric.py k8s/3vo-fabric/fabric_edge.py
```
Expected prefixes: `52908f12…c1a2`, `cc26881d…eeed`, `9d94df47…bee1`, `38c297e8…04ad`.

## Step 2 — Fetch onto the owner host (read-only check, applies nothing) [owner host]

```bash
N3XUS_BASE=https://work-1-ejigpdholkmyyjmt.prod-runtime.all-hands.dev \
N3XUS_FABRIC_DEST=$HOME/n3xus-fabric-3vo \
bash <(curl -fsSL https://work-1-ejigpdholkmyyjmt.prod-runtime.all-hands.dev/get-fabric.sh) --check
```
> If you cloned in Step 0, run it from the checkout instead:
> `cd k8s/3vo-fabric && N3XUS_BASE=file://$PWD ./get-fabric.sh --check` is **not**
> supported (http(s) only) — just use `./install.sh` directly in Step 3.

Expected tail:
```
[ok]   configmap files: ['adapter_server.py', 'backend_driver.py', 'engine_fabric.py', 'fabric_edge.py']
[ok]   containers: ['fabric', 'adapter', 'edge']
CHECK OK. Nothing applied.
```
Record the three SHA256 lines it prints as fetch evidence.

## Step 3 — Install into k3s [owner host, authorized infra action]

```bash
# namespace must exist (install.sh refuses otherwise)
kubectl create namespace n3xus-activation --dry-run=client -o yaml | kubectl apply -f -

cd "$HOME/n3xus-fabric-3vo"      # or: cd puabo_trio-build/k8s/3vo-fabric
./install.sh --dry-run           # server-side validation, applies nothing
./install.sh --apply             # generates token once, applies, waits for rollout
./install.sh --status            # deployment / pods / svc / endpoints
```
Expected:
- `--dry-run` → `DRY RUN OK. Nothing applied.`
- `--apply` → `rollout complete`, `service endpoints: <ip>`, in-cluster `200`
- `--status` → `endpoints: <ip>` (not "service has no endpoints")

## Step 4 — Verify the runtime contract [owner host]

```bash
NS=n3xus-activation
kubectl -n $NS port-forward svc/n3xus-fabric-3vo 8080:80 &
sleep 2
TOKEN=$(kubectl -n $NS get secret fabric-token -o jsonpath='{.data.N3XUS_OPENHANDS_API_TOKEN}' | base64 -d)

# 1) health (no auth by design)
curl -s http://127.0.0.1:8080/health
# expect: {"status": "ok", "adapter": "n3xus-openhands", "backend": "BOUND"}

# 2) missing handshake -> 451
curl -s -o /dev/null -w "%{http_code}\n" -X POST http://127.0.0.1:8080/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"COD3R_20D","messages":[{"role":"user","content":"alpha beta gamma"}]}'

# 3) wrong token -> 401
curl -s -o /dev/null -w "%{http_code}\n" -X POST http://127.0.0.1:8080/v1/chat/completions \
  -H 'X-N3XUS-Handshake: 55-45-17' -H 'Authorization: Bearer wrong' \
  -H 'Content-Type: application/json' \
  -d '{"model":"COD3R_20D","messages":[{"role":"user","content":"alpha beta gamma"}]}'

# 4) valid -> 200, inference_performed=false
curl -s -X POST http://127.0.0.1:8080/v1/chat/completions \
  -H 'X-N3XUS-Handshake: 55-45-17' -H "Authorization: Bearer $TOKEN" \
  -H 'Content-Type: application/json' \
  -d '{"model":"COD3R_20D","messages":[{"role":"user","content":"alpha beta gamma"}]}' \
  | python3 -c 'import sys,json;d=json.load(sys.stdin);print(d["choices"][0]["message"]["content"]);print("inference_performed:",d["inference_performed"])'
```
Expected: `451`, `401`, then `200` with `inference_performed: False` and a
deterministic COD3R_20D payload (`"engine": "COD3R_20D"`, language stats + code
analysis; no prose, no inference).

## Step 5 — Verify probes and diagnose if needed [owner host]

```bash
bash diag.sh          # per-container probe timing, proxy env, CFS throttling, logs
```
Expected: probe rc=0 in milliseconds; `nr_throttled/nr_periods` low (not ~99%).
If a container crashloops, `nr_throttled` high means throttling, not app fault.

## Step 6 — Ingress + TLS (Merkle) — F5 RESOLVED: Option 1 [owner host]

Decision: **Option 1.** The Ingress moves into `n3xus-activation` and targets the
in-repo Service `n3xus-fabric-3vo`. Rationale: a Kubernetes Ingress backend cannot
cross namespaces, and Traefik does not reliably support ExternalName backends, so
a `default`-namespace proxy Service (Option 2) would not be robust. Keeping
Ingress + Service + TLS secret in one namespace is the standard, version-safe
topology. Option 2 is recorded as rejected in the launch record
(`LAUNCH_2027-01-01_3VO_GRAND_CASINO_3S.md`).

Corrections baked into the manifests:
- Ingress namespace `default` -> `n3xus-activation`; backend
  `fabric-addin-service` -> `n3xus-fabric-3vo:80`.
- Traefik does not strip the path prefix, so `fabric-strip-middleware.yaml`
  rewrites `/fabric/*` -> `/*`. Without it, `/fabric/health` returns 404.
- TLS secret must be in `n3xus-activation`; the watcher default `NAMESPACE` is
  updated, and a copy-from-`default` fallback is documented in `PUABO_TRIO_TLS.md`.

Apply order (validate first):
```bash
# 1) confirm the Traefik Middleware CRD version, pick the apiVersion accordingly
kubectl api-resources --api-group=traefik.io || kubectl api-resources --api-group=traefik.containo.us

# 2) validate (server-side, applies nothing)
kubectl apply --dry-run=server -f puabo_deploy_artifacts/fabric-strip-middleware.yaml
kubectl apply --dry-run=server -f puabo_deploy_artifacts/puabo-ingress-merkle.yaml

# 3) apply the middleware BEFORE the ingress
kubectl apply -f puabo_deploy_artifacts/fabric-strip-middleware.yaml
kubectl apply -f puabo_deploy_artifacts/puabo-ingress-merkle.yaml

# 4) bind Merkle TLS (secret must be in n3xus-activation)
TARGET_HOST=puabo.trio.3vo ./puabo_deploy_artifacts/wait_and_patch_merkle.sh
```

Verify the `/fabric` route through the strip middleware:
```bash
curl -sk https://puabo.trio.3vo/fabric/health
# expect: {"status":"ok","adapter":"n3xus-openhands","backend":"BOUND"}
curl -sk -o /dev/null -w "%{http_code}\n" https://puabo.trio.3vo/fabric/v1/models \
  -H 'X-N3XUS-Handshake: 55-45-17' -H "Authorization: Bearer $TOKEN"
# expect: 200
```

## Step 7 — Acceptance checklist

| # | Check | Expected | Pass? |
|---|---|---|---|
| 1 | `gen-configmap.sh` reproduces ConfigMap | byte-identical | ☐ |
| 2 | Vendored SHA256 match README | 4/4 match | ☐ |
| 3 | `get-fabric.sh --check` | `CHECK OK. Nothing applied.` | ☐ |
| 4 | `install.sh --dry-run` | `DRY RUN OK.` | ☐ |
| 5 | `install.sh --apply` | `rollout complete` | ☐ |
| 6 | `install.sh --status` | endpoints present | ☐ |
| 7 | `/health` | `backend: BOUND` | ☐ |
| 8 | missing handshake | `451` | ☐ |
| 9 | wrong token | `401` | ☐ |
| 10 | valid chat | `200`, `inference_performed: false` | ☐ |
| 11 | direct `:8791/v1/chat/completions` | `501 not_a_language_model` | ☐ |
| 12 | Ingress `/fabric/health` (Option 1 + StripPrefix + TLS) | `backend: BOUND` | ☐ |
| 13 | `puabo.trio.3vo` cert served | Merkle secret bound in `n3xus-activation` | ☐ |

## Rollback

```bash
kubectl -n n3xus-activation delete deploy n3xus-fabric-3vo svc n3xus-fabric-3vo cm fabric-src
# optional: remove the token
kubectl -n n3xus-activation delete secret fabric-token
# revert a TLS patch if applied
kubectl patch ingress puabo-trio-ingress -n default --type='json' -p='[{"op":"remove","path":"/spec/tls"}]'
```
`gen-configmap.sh` only writes inside the repo; `git checkout -- k8s/3vo-fabric/fabric-src.yaml` reverts it.

## Do not do (protected / out of scope)

- No blind `kubectl apply` of `puabo-ingress-certmanager.yaml` (legacy ACME, conflicts with Merkle).
- No Docker/PM2; no ACME/Let's Encrypt; no replacing Q-AXIS/image/WASM/crypto.
- No Card 7 arming/dispatch, no DSWF-RWA ledger mutation, no v:M3D slot changes without separate owner authorization.
- No `localhost` as a live endpoint in inventories.

## Known open items (owner host / authorization)

- Live pod and endpoint state — owner host only.
- Ingress → Service topology (F5) — **resolved: Option 1** (Ingress in `n3xus-activation` → `n3xus-fabric-3vo`; see Step 6).
- Merkle TLS secret `puabo-trio-tls` issuance — owner Merkle engine.
- `/opt/n3x/language_policy` (SEALED) and `ADDIN_INVENTORY.json` — not in this repo.
- `MINIKUBE_HOME` host path — host filesystem.

## Evidence to capture for the record

For each step: command, raw output, timestamp, exit code, and the SHA256 of any
artifact fetched. Keep them with the existing receipts; do not overwrite
`RECEIPT.md` history.
