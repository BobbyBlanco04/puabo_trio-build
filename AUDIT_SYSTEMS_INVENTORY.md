# Systems / Inventory Audit — PUABO:TRIO:3VO

Audit date: 2026-12-27. Scope: `BobbyBlanco04/puabo_trio-build` (branch `main`).
Method: read-only inspection of every tracked file, then local execution of the
shipped fabric, adapter, edge relay and probe logic. Nothing was applied to a
cluster. Status vocabulary follows `RECONCILIATION_WORKFLOW.md`.

## 1. Session inventory (the handoff list provided)

Every entry below targets the same repository, branch and model, so they are
one line of work, not independent deployments. Titles/dates were duplicated in
the supplied list; the distinct sessions are:

| # | Session | Created | Repo | Branch | Model label |
|---|---|---|---|---|---|
| A | Conversation `735f5` / "Continue prior conversation from 2h ago" | 2026-12-21 00:01 | puabo_trio-build | main | openhands/deepseek-v4.1-flash |
| B | "PUABOAI Custom Agent No Dependencies" | 2026-11-06 11:17 | puabo_trio-build | main | openhands/deepseek-v4.1-flash |
| C | "Execute N3XUS 12H Recovery Handoff Fully" | 2026-12-22 09:54 | puabo_trio-build | main | openhands/deepseek-v4.1-flash |
| D | "proceed to fully research and fix everything… launched it all" | 2026-12-21 / 2026-12-22 (ambiguous) | puabo_trio-build | main | openhands/deepseek-v4.1-flash |

Inventory notes:

- The list repeats each entry about twice. Deduplicated count: **4 sessions**,
  not the ~9 lines shown.
- All four point at the same commit lineage. This repository history is a
  single grafted commit (`e2d5b70`), so there is no per-session commit trail to
  attribute work to individual conversations.
- Model label `openhands/deepseek-v4.1-flash` is not one of the platform's
  documented LLM profiles. Treat it as a legacy/custom label, `NOT_VERIFIED` as
  a currently-served model. This does not affect the repository contents.
- No session produced a distinct deployment. Counts of conversations are
  inventory figures, not proof of separate launches.

## 2. Repository systems inventory

One component is real and testable: the **n3xus-fabric-3vo** virtual fabric
(three containers in one pod). The rest is policy, ingress and TLS plumbing.

| Area | Files | What it is | Verified |
|---|---|---|---|
| Fabric build | `k8s/3vo-fabric/{fabric-deploy,fabric-src}.yaml`, `fabric_edge.py`, `gen-configmap.sh`, `install.sh`, `get-fabric.sh`, `diag.sh` | 3-container pod, source shipped in a ConfigMap | yes, locally |
| Build sources | `adapter_server.py`, `backend_driver.py`, `addin/3vo/implementation/engine_fabric.py` | vendored this audit so the ConfigMap is reproducible | yes |
| Ingress / TLS | `puabo_deploy_artifacts/puabo-ingress-merkle.yaml`, `puabo-ingress-certmanager.yaml`, `wait_and_patch_merkle.sh`, `PUABO_TRIO_TLS.md` | Traefik + Merkle secret; legacy cert-manager kept as reference | parsed only |
| Identity / docs | `README.md`, `RECONCILIATION_WORKFLOW.md`, `PUABO_TRIO_3VO_EVOLUTION.md`, `PUABO_TRIO_Platform_Stack.md`, `PUABO_TRIO_Deploy_CMD.md`, `puabo-trio-3vo.stack.json` | policy + machine manifest | parsed only |

Fabric topology (as shipped):

```
edge :8080 0.0.0.0 ──relay──▶ 127.0.0.1:8766 adapter ──▶ 127.0.0.1:8791 fabric
```

## 3. Verification performed

| Check | Result |
|---|---|
| All shell scripts `bash -n` | pass (install, gen-configmap, get-fabric, diag, wait_and_patch) |
| All YAML parses | pass (ConfigMap, Secret+Deployment+Service, 2 Ingress, ClusterIssuer) |
| `puabo-trio-3vo.stack.json` parses | pass |
| Embedded Python compiles | pass (adapter, backend, engine, edge) |
| `engine_fabric.py --selftest` | pass (14 checks, 0 failures) |
| End-to-end: fabric+adapter+edge, health | `backend: BOUND` via :8766 and :8080 |
| Handshake gate | missing `X-N3XUS-Handshake` → **451** |
| Token gate | wrong bearer → **401** |
| Chat completion | **200**, `inference_performed: false` |
| Direct `POST :8791/v1/chat/completions` | **501 not_a_language_model** |
| Shipped `awk` probe | rc=0 on live port, rc=1 on dead port |
| `gen-configmap.sh` | reproduces `fabric-src.yaml` **byte-for-byte** |
| `get-fabric.sh --check` over real HTTP | fetch + validate + hashes pass |

Conclusion: the fabric implementation is sound and matches its documentation.
The defects were in the *build/reproducibility and documentation* layer, not the
runtime code.

## 4. Findings and fixes

| # | Finding | Severity | Fix |
|---|---|---|---|
| F1 | `gen-configmap.sh` referenced `adapter_server.py`, `backend_driver.py`, `addin/3vo/implementation/engine_fabric.py`, none of which existed in the repo. The ConfigMap could not be regenerated; `./gen-configmap.sh` exited 2. | High | Vendored the three sources byte-exact from `fabric-src.yaml`; regeneration now reproduces the ConfigMap identically. |
| F2 | `k8s/3vo-fabric/README.md` "Probes" section documented `wget` probes; the shipped manifest uses `awk` `/proc/net/tcp` probes. | Medium (doc drift) | README now documents the `awk` probe and the port hex values. |
| F3 | `RECEIPT.md` recorded the `wget` fix as current; the manifest had moved to `awk`. | Low (evidence drift) | Added an additive addendum; original incident record preserved. |
| F4 | `get-fabric.sh` defaulted `N3XUS_BASE` to a specific, almost-certainly-dead runtime host (`work-1-excdxjoaxomfkgyf…`). A default run would fetch from a stale URL. | High (silent wrong source) | Removed the stale default; the script now fails closed and requires `N3XUS_BASE`. |
| F5 | `puabo-ingress-merkle.yaml` routed to `fabric-addin-service` in `default`, but the fabric Service is `n3xus-fabric-3vo` in `n3xus-activation`. A Kubernetes Ingress cannot target a Service in another namespace; and Traefik does not strip the `/fabric` path prefix. | Medium (routing) | **Resolved (Option 1):** Ingress moved to `n3xus-activation` → `n3xus-fabric-3vo:80`; added `fabric-strip-middleware.yaml` (Traefik StripPrefix) so `/fabric/*` reaches the adapter's root routes; TLS watcher/doc moved to `n3xus-activation`. |
| F6 | `k8s/3vo-fabric/README.md` referenced `addin/3vo/implementation/ADDIN_INVENTORY.json`, which is not in the repo. | Low | Noted the file is an owner-side artifact not vendored here. |
| F7 | `__pycache__/` appeared when running the sources; no `.gitignore`. | Low | Added `.gitignore` for `__pycache__/` and `*.pyc`. |

SHA256 of the three vendored sources (matches `k8s/3vo-fabric/README.md`):

```
52908f12…c1a2  adapter_server.py
cc26881d…eeed  backend_driver.py
9d94df47…bee1  addin/3vo/implementation/engine_fabric.py
38c297e8…04ad  k8s/3vo-fabric/fabric_edge.py
```

## 5. Open items (cannot be closed from this sandbox)

These require the owner host, a live cluster, or separate authorization. They
are `NOT_VERIFIED`, not failures of the work above.

| Item | Why it cannot be closed here |
|---|---|
| Live pods / `n3xus-fabric-3vo` endpoints | No `kubectl` and no cluster in the sandbox |
| Ingress → Service topology (F5) | Resolved in manifests (Option 1); live 200 still needs the cluster |
| Merkle TLS secret `puabo-trio-tls` issuance | Produced by the owner-host Merkle engine |
| `/opt/n3x/language_policy` (SEALED) | Path absent; zero references in the repo |
| `MINIKUBE_HOME=F:\.minikube` reality | Needs the host filesystem |
| `ADDIN_INVENTORY.json` cross-check | Owner-side artifact, not in repo |
| Card 7 / DSWF-RWA ledger / v:M3D per-slot | Protected; require separate explicit owner authorization |

## 6. Status

| Gate | Status | Basis |
|---|---|---|
| `IMPLEMENTATION_COMPLETE` | yes | Repository contents |
| `TESTED` | yes | Section 3, local execution |
| `DEPLOYED` | owner-attested only | `RECEIPT.md` (owner host) |
| `LIVE_VERIFIED` | owner-attested only | `RECEIPT.md` (owner host) |
| `SEALED` | no | Not claimed |
| Cluster launch from this audit | not performed | No cluster access by design |
