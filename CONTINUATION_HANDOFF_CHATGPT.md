# Continuation Handoff — ChatGPT (3VO / PUABO:TRIO:3VO + Skycoin)

Prepared: 2026-12-31 · Owner: Robert White (PUABO BLAC LLC)
Repo: https://github.com/BobbyBlanco04/puabo_trio-build · Branch: `main`
Head at handoff: **`64d3bd8`**
Purpose: let another agent continue without re-deriving state or repeating
already-fixed mistakes.

---

## 0. How to use this

- Trust the **Verified state** section; it was confirmed by command output on the
  owner host.
- The deploy is **idempotent**. Re-running it is safe and changes nothing.
- Single launcher:
  ```bash
  curl -fsSL https://raw.githubusercontent.com/BobbyBlanco04/puabo_trio-build/main/deploy_3vo_online.sh | bash
  ```
- **Owner rule: zero external dependencies.** TLS is issued internally by the
  build. DNS and routing are handled by the owner's internal systems. Do **not**
  instruct the owner to configure external DNS, routers, or a CA.

---

## 1. Verified state (as of `64d3bd8`)

| Item | Value |
|---|---|
| Repo head | `64d3bd8` |
| Engine / model | `COD3R_20D` (deterministic; `inference_performed: false`) |
| Namespace | `n3xus-activation` |
| Deployment | `n3xus-fabric-3vo` (1/1) |
| Service | `n3xus-fabric-3vo` ClusterIP `10.43.2.106`, port 80 → edge 8080 → adapter 8766 → fabric 8791 |
| Ingress | `puabo-trio-ingress`, class `traefik`, address `172.30.111.31`, ports 80/443 |
| Ingress hosts | `puabo.trio`, `puabo.trio.3vo`, `3vo.online`, `www.3vo.online` on path `/fabric` |
| StripPrefix | Middleware `fabric-strip` (`/fabric` → `/`) in `n3xus-activation` |
| TLS | `3vo-online-tls` (3vo.online/www) + `puabo-trio-tls` (puabo.*) |
| Health | in-cluster `Host: 3vo.online` and `Host: puabo.trio.3vo` both `BOUND` |
| Fabric token | secret `fabric-token`, key `N3XUS_OPENHANDS_API_TOKEN` |
| Host | `WIN-JFQE6MO6235` (WSL2 k3s node `172.30.111.31`) |

`3vo-online-tls` SANs: `DNS:3vo.online, DNS:www.3vo.online, DNS:puabo.trio,
DNS:puabo.trio.3vo, DNS:localhost, IP:127.0.0.1, IP:172.30.111.31`.

---

## 2. What changed (and why)

| Commit | Change |
|---|---|
| `4123d22` | `fix_endpoints.sh` — removes orphan EndpointSlices that cause Traefik 502 |
| `470a923` | Council Layer 19 sealer + chain verifier (`n3x/autonomous_council/`) |
| `fc13afc` | `3vo.online` + `www.3vo.online` Ingress hosts; `deploy_3vo_online.sh`; handoff update |
| `8e22089` | stdin-swallow fix: `kubectl run -i` now fed `/dev/null` in `install.sh`, `fix_endpoints.sh`, `deploy_3vo_online.sh` |
| `64d3bd8` | `issue_3vo_tls.sh` — internal `3vo.online` certificate, no external CA |

Bugs already fixed — do not reintroduce:

1. **Stale checkout** → `repair.sh` does `git reset --hard origin/main`.
2. **Wrong-namespace Ingress** (old manifest had `namespace: default` + `fabric-addin-service`) → corrected to `n3xus-activation` → `n3xus-fabric-3vo`.
3. **Traefik 502** → orphan EndpointSlice `n3xus-fabric-3vo-1` (`10.42.0.103`) deleted; only the live pod endpoint remains.
4. **Heredoc swallowing** → any `kubectl run -i` inside a script must have `< /dev/null`.
5. **raw.githubusercontent.com cache** → when verifying a just-pushed file, use the commit-SHA URL, not `main`.

---

## 3. Scripts

| Script | Purpose |
|---|---|
| `bootstrap.sh` | clone to `~`, install kubectl if missing, ensure namespace, dry-run |
| `repair.sh` | hard-sync checkout, delete wrong-namespace Ingress, copy TLS secret, re-apply, bind TLS |
| `fix_endpoints.sh` | delete endpoints that do not match a running pod (fixes 502) |
| `deploy_3vo_online.sh` | one-shot deploy: sync, fabric, middleware, Ingress (4 hosts), stale-endpoint cleanup, internal TLS, in-cluster verify |
| `issue_3vo_tls.sh` | create `3vo-online-tls` with 3vo.online SANs if absent; bind Ingress TLS. Never overwrites an existing secret |
| `n3x/autonomous_council/seal_layer_19.sh` | create additive Layer 19 binding layers 16/17/18 to the build |
| `n3x/autonomous_council/verify_council_chain.sh` | read-only check of layers 16–19 (files, sha512, JSON, handshake, build binding) |

All scripts are idempotent. `install.sh` modes: `--dry-run`, `--apply`, `--status`.

---

## 4. Council chain (sealed on owner host)

Base: `/opt/n3x/autonomous_council/`. Each layer dir has its JSON + `MANIFEST.sha512`, files `chmod 0444`.

| Layer | Path (under base) | Notes |
|---|---|---|
| 01 | `additive_layer_01/council_substrate.json` | |
| 02 | `additive_layer_02_full_build/tracks_and_origins.json` | |
| 03 | `additive_layer_03_sole_sovereign/sole_sovereign_roster.json` | |
| 04 | `additive_layer_04_scholar_verified/unified_solution.json` | |
| 05 | `additive_layer_05_master_launcher/master_launcher_manifest.json` | |
| 06 | `additive_layer_06_operating_agreement_handoff/openhands_task_handoff.json` | |
| 07 | `additive_layer_07_complete_packet/layer_chain_index.json` | |
| 08 | `additive_layer_08_unified_legal_instrument/agent_ingestion_manifest.json` | |
| 09 | `additive_layer_09_nye_ball_drop/nye_2027_ball_drop_launch.json` | |
| 10 | `additive_layer_10_45day_final_inventory/inventory_45day_20261115_20261230.json` | |
| 11 | `additive_layer_11_quad_coin_monetization/quad_coin_monetization_spec.json` | `QUAD:COIN` |
| 12 | `additive_layer_12_quad_coin_equilibrium/quad_coin_equilibrium_model.json` | |
| 13 | `additive_layer_13_unified_legal_monetization/unified_legal_monetization_addendum.json` | |
| 14 | `additive_layer_14_article_viii_and_rollup/article_viii_cer_and_quad_coin_addendum.txt` + `master_rollup_layers_01_to_14.json` | |
| 15 | `additive_layer_15_parity_receipt/parity_receipt_layers_01_to_14.json` | 14 manifests / 15 files |
| 16 | `additive_layer_16_hplc_master_bind/hplc_master_bind.json` | 15 manifests / 16 files; ss58 + entity slots (null) |
| 17 | `additive_layer_17_hplc_council_execution/hplc_council_execution_order.json` | **referenced by 18; verify it exists** |
| 18 | `additive_layer_18_autonomous_internal_seal/autonomous_internal_seal.json` | entity authority, `QUAD:COIN`, CER unit |
| 19 | `additive_layer_19_build_alignment/hplc_build_alignment.json` | created by `seal_layer_19.sh`; binds 16/17/18 by SHA-512 to the build |

All seals assert: `mode: additive_read_only_zero_code`, `docker_allowed: false`,
`network_calls: false`, `v_link_touched: false`, `handshake: 55-45-17`.

**First action:** run `bash n3x/autonomous_council/verify_council_chain.sh`.
If Layer 17 is missing, stop and report — Layer 18 binds to it.

---

## 5. Skycoin — current task thread

Status: **active, owner-driven.** The build does **not** yet contain a Skycoin
integration. Every council seal currently asserts `network_calls: false`.

### Known

- Council monetization is denominated in `QUAD:COIN` (layers 11, 12, 18).
- CER unit cites NRS `104B.12102 / 104B.12105 / 104B.12107(3)` (layer 18).
- Layer 16 has `public_ss58_slots` (`primary_ss58`, `cold_backup_ss58`,
  `rotation_ss58`) — all currently `null`.
- Skycoin (SKY) is the external chain in scope for this task.

### Must confirm before writing code

1. **Network**: Skycoin mainnet or testnet; node RPC/API base URL; fiber node.
2. **Address model**: Skycoin uses its own base58 addresses, not `ss58`. Confirm
   whether `public_ss58_slots` are placeholders, a different chain, or to be
   replaced.
3. **Asset mapping**: is `QUAD:COIN` 1:1 with SKY, a basket, or a separate
   ledger? Where is custody?
4. **Coin Hours**: Skycoin transactions consume Coin Hours; define accounting.
5. **Authorization**: any Skycoin RPC is a network call. The current seals say
   `network_calls: false`. A Skycoin integration must be a **new layer** that
   explicitly sets `network_calls: true` and carries owner authorization.
   Do **not** mutate layers 1–19.

### Next actions for ChatGPT

1. Verify the chain: `bash n3x/autonomous_council/verify_council_chain.sh`.
2. If Layer 17 is missing, report it; do not proceed past it.
3. Seal Layer 19 if absent: `bash n3x/autonomous_council/seal_layer_19.sh`.
4. Draft (do not apply) a **Layer 20 “Skycoin binding”** spec containing the
   confirmed answers above. Keep it additive and read-only until authorized.
5. Do not enable network calls until the owner authorizes Layer 20.

---

## 6. Operating rules (do not violate)

- No ACME / Let's Encrypt. TLS is internal (`issue_3vo_tls.sh`) or Merkle-issued.
- No Docker / PM2.
- Do not modify layers 1–19. Add new layers only.
- Do not instruct the owner to configure external DNS, routers, or CAs.
- No Card 7 arming, DSWF-RWA ledger mutation, or v:M3D slot changes without
  separate owner authorization.
- Legal citations are not assertions of legal correctness; `counsel_review_signoff`
  remains `null` in the seals.

---

## 7. Verification commands

```bash
# fabric health (in-cluster)
kubectl -n n3xus-activation get deploy n3xus-fabric-3vo
kubectl -n n3xus-activation get svc n3xus-fabric-3vo

# ingress + TLS
kubectl -n n3xus-activation get ingress puabo-trio-ingress -o wide
kubectl -n n3xus-activation get secret 3vo-online-tls puabo-trio-tls

# engine identity
kubectl -n n3xus-activation get deploy n3xus-fabric-3vo \
  -o jsonpath='{range .spec.template.spec.containers[?(@.name=="adapter")]}{range .env[*]}{.name}={.value}{"\n"}{end}{end}' \
  | grep -E 'MODEL|ENGINE'

# end-to-end through Traefik
kubectl -n n3xus-activation run v3 --rm -i --restart=Never \
  --image=python:3.12-alpine --quiet -- python3 -c "
import urllib.request
print(urllib.request.urlopen(urllib.request.Request(
  'http://traefik.kube-system/fabric/health',
  headers={'Host':'3vo.online'}), timeout=5).read().decode())
" < /dev/null

# council chain
bash n3x/autonomous_council/verify_council_chain.sh
```

Expected: `{"status": "ok", "adapter": "n3xus-openhands", "backend": "BOUND"}`.

---

## 8. Open items / risks

- **Layer 17 presence** — Layer 18 binds to it; verify before trusting the chain.
- **Certificate trust** — `3vo-online-tls` is internal/self-signed. If the owner's
  internal CA replaces it, `issue_3vo_tls.sh` leaves it untouched.
- **WSL IP drift** — the k3s node IP can change on WSL restart; the Windows
  portproxy would need the new IP. This is owner-internal.
- **Legal** — CER citations and entity details require counsel sign-off.
- **Skycoin** — no integration exists yet; see §5 before writing anything.

---

## 9. Non-goals in this repo

`state_seal/backup_key.py`, `tools/n3x/COD3R_20D_run.sh`, and `find_casino.sh`
are **not** part of `puabo_trio-build`. Do not look for them here.
