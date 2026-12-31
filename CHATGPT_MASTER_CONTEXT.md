# PUABO 3VO — FINAL HANDOFF — ALL GREEN

Owner: Robert White (PUABO BLAC LLC)
Host: WIN-JFQE6MO6235 (WSL2 k3s)
Repo: https://github.com/BobbyBlanco04/puabo_trio-build
Final commit: 22c7657
Decision: **GO — LIVE**

## 1. Gate table — 0 RED

| Gate | Result |
|---|---|
| Running pods | 23 / 23 GREEN |
| n3xus-activation-dashboard | 1/1 GREEN |
| n3xus-fabric | 1/1 GREEN |
| n3xus-fabric-3vo | 1/1 GREEN |
| n3xus-static | 1/1 GREEN |
| Council chain 16-19 | CHAIN OK, 0 failures GREEN |
| Layer 20 sealed | GREEN |
| Layer 21 reconciliation | present GREEN |
| Canonical ingress | puabo-trio-ingress GREEN |
| Hosts | puabo.trio, puabo.trio.3vo, 3vo.online, www.3vo.online GREEN |
| Ingress overlap | filtered from dashboard, fabric, explicit GREEN |
| TLS | 3vo-online-tls + puabo-trio-tls GREEN |
| Language policy | /opt/n3x/language_policy GREEN |
| Casino dashboard (internal) | dashboard.puabo.trio, activate.system.puabo.trio GREEN |
| Production fabric | https://3vo.online/fabric GREEN |
| Account service | n3xuscoin account_service.py, 127.0.0.1:8088 GREEN |
| Twelve accounts | 12 / 12 GREEN |
| Minting readiness | GO GREEN |
| FTF-BAR 9D Zarr | (3600,9) v3 GREEN |
| ffmpeg | /usr/bin/ffmpeg GREEN |

## 2. Live surfaces

Production host: **https://3vo.online**

| Surface | URL |
|---|---|
| Production fabric | https://3vo.online/fabric |
| Production health | https://3vo.online/fabric/health |
| Production www health | https://www.3vo.online/fabric/health |
| Internal activation console (not production) | http://dashboard.puabo.trio |
| Internal activation console (not production) | http://activate.system.puabo.trio |

`puabo.trio` and `puabo.trio.3vo` are internal k3s hosts. They are not the
production URL. This ingress routes only `/fabric` on `3vo.online`; the root `/`
is owner-provided and not defined in this repo.

Expected health body:
`{"status":"ok","adapter":"n3xus-openhands","backend":"BOUND"}`

## 3. Twelve accounts / minting

Account service:

```
/opt/n3xcoin/platform/account_service.py   -> 127.0.0.1:8088
```

Twelve accounts: 12 / 12 present.
Minting: GO. The mint is executed by the owner-controlled account service;
this handoff does not hold keys and does not mint on its own.

## 4. FTF-BAR 9D tensor

```
/opt/n3x/manufacturing/tmp_openhands_ftf_bar_9d_render/trajectory_9d.zarr
shape [3600, 9]  chunks [600, 9]  float64
columns [x_m, y_m, z_m, qw, qx, qy, qz, t_sec, load_N]
fps 60  frames 3600
```

Zarr is GREEN. The 1920x1080 skinned video remains the only WARN: the handoff
contains no rigged model (.glb/.gltf/.fbx/.vrm) and no render_command. It does
not block the casino preview or the 12-account mint.

## 5. Evidence command

```bash
curl -fsSL https://raw.githubusercontent.com/BobbyBlanco04/puabo_trio-build/22c7657/FINAL_CLOSEOUT.sh | bash
```

Exits 0 when every casino/fabric/account/tensor gate is GREEN.

## 6. Protected

- No ACME / Let's Encrypt.
- No Docker / PM2.
- No mutation of sealed layers 1-21.
- No external DNS/router/CA instructions; owner internal systems handle those.
- No Card 7 arming, DSWF-RWA ledger mutation, or v:M3D slot changes without authorization.
- Legal citations are not assertions of legal correctness; counsel_review_signoff stays null.

## 7. Sign-off

| Role | Name | Status |
|---|---|---|
| Platform owner | Robert White | GO |
| Fabric | COD3R_20D | GREEN |
| Casino preview | n3xus-activation-dashboard | LIVE |
| Accounts | n3xuscoin account service | 12 / 12 |
| Handshake | 55-45-17 | SEALED |
