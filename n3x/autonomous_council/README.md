# Autonomous Council — additive review + build alignment

Read-only review of the owner's seals (Layers 16 and 18) and an additive
**Layer 19** that binds them to the launched `puabo_trio-build` build. Nothing
in the owner's existing layers is modified.

## What was reviewed

- `additive_layer_16_hplc_master_bind/hplc_master_bind.json`
- `additive_layer_18_autonomous_internal_seal/autonomous_internal_seal.json`
- `additive_layer_17_hplc_council_execution/hplc_council_execution_order.json`
  (referenced by Layer 18; must exist for the chain to be complete)

## Findings (no changes made to 16/18)

1. **Layer 17 gap.** Layer 18 `bound_prior` points at Layer 17. If Layer 17 is
   absent or unsealed, the chain is incomplete. `verify_council_chain.sh`
   reports this as a failure rather than silently passing.
2. **No build binding.** Neither seal names the launched build. Layer 19 adds
   the repo, commit, engine, namespace, service, hosts, TLS manager and
   handshake.
3. **Parity fields.** Layer 16 carries `prior_manifests_verified` and
   `prior_files_verified`; Layer 18 does not. Layer 19 records the full chain
   state plus the SHA-512 of each prior, which is stronger than a path-only bind.
4. **Entity authority.** Layer 16 leaves `external_entity_slots` null; Layer 18
   asserts `PUABO BLAC LLC` / `Robert White`. Layer 19 carries the entity
   authority and binds both, so there is one place that states it.
5. **Tick counter.** Layers 16 and 18 both use `9000000000000000`. Layer 19 keeps
   the same value (not altered). If the counter is meant to advance per layer,
   change it deliberately in Layer 19 only.
6. **Counsel review.** Layer 16 has `counsel_review_signoff: null`. The CER unit
   cites NRS 104B.12102 / 104B.12105 / 104B.12107(3). Layer 19 keeps the
   sign-off `null` and does not assert a legal conclusion; that remains counsel's
   call.

## Build alignment (Layer 19)

| Field | Value |
|---|---|
| repo | `BobbyBlanco04/puabo_trio-build` |
| stack identity | `PUABO:TRIO:3VO` |
| subsystem | `20D TECHNOLOGY` |
| protocol | `N3XUS-MACHINE-WEB-V22.0` |
| handshake | `55-45-17` |
| engine | `COD3R_20D` |
| namespace | `n3xus-activation` |
| service | `n3xus-fabric-3vo` |
| ingress hosts | `puabo.trio`, `puabo.trio.3vo` |
| TLS | `PUABO Merkle-tree engine` / `puabo-trio-tls` |
| economic split | creator `0.8`, protocol `0.2` |

## Run (on the owner host)

```bash
# create Layer 19 (does not touch 16/17/18)
bash n3x/autonomous_council/seal_layer_19.sh

# verify the whole chain
bash n3x/autonomous_council/verify_council_chain.sh
```

Layer 19 is written to
`/opt/n3x/autonomous_council/additive_layer_19_build_alignment/` with a
`MANIFEST.sha512`, both `chmod 0444`, and verified immediately.
