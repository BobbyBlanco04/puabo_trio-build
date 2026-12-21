# Open items — findings, 2026-12-21

Three items were carried as "open". Two are now resolved against the code.
One was my own error and is withdrawn.

## 1. "99 engines" — FALSE, and the count is non-deterministic

The claim appears in `TECHNICAL_BRIEFING_N3XUS_20261207.md:121` as
**[FACT]**: `sovereign_layer.build_layer()` builds **99 engines: 10 base + 89
plugin**.

Measured:

| Tree | plugin files | plugin engines | registry |
|---|---|---|---|
| `engine_fabric.py` (base only) | — | — | **10** |
| `release/` | 19 | 187 | **197** |
| `release/` seen from repo root | 19 | 190 | **200** |
| `dist/n3x_merkle_live_20261205/` | 26 | 230 | **240** |
| `dist/n3x_merkle_full_20261211T030000Z/` | 26 | 230 | **240** |

No tree yields 99. The doc's "89 plugin" matches none of 187, 190, or 230.

### The real defect: same code, two answers

`build_layer()` resolves its plugin directory absolutely, so the count should
not depend on where you stand. It does:

```
cd /workspace/project/release   ->  registry 197
cd /workspace/project           ->  registry 200
```

Cause: `release/plugins/plugin_kernel_layer9.py` imports `n3x_kernel_layer9`,
which lives at the repo root, not in `release/`. From `release/` the import
fails, the plugin records `ModuleNotFoundError`, and 3 engines silently vanish:

```
n3x.kernel.layer9.lift
n3x.kernel.layer9.status
n3x.kernel.layer9.verify
```

`load_plugins()` records each plugin's contribution as a **delta** against the
live registry (`set(self.engines) - before`), so a plugin that is shadowed or
already partially registered reports fewer engines without any error surfacing
at the top level. A count is therefore a function of import order and cwd.

**Fix direction:** pin `n3x_kernel_layer9` into the plugin tree (or make the
plugin add its parent to `sys.path`), and assert the engine count against a
committed constant instead of quoting it in prose. Until then, any number in a
document is unfalsifiable.

## 2. RTP leak — DOES NOT REPRODUCE; my earlier figure was wrong

I previously reported "floor advertises 95.81%, pays 98.51%, +2.70pp leak."
That is not reproducible against `3vo_grand/n3x_openora_base.py`
(sha256 `b611a824…de8e`):

```
line_rtp     : 0.930072457957
jackpot_rtp  : 0.02800000
total_rtp    : 0.958072457957   ->  95.8072%
declared_ppm : 249
max_ppm      : 1000000
```

Advertised 95.81%, computed 95.8072%. Inside the contract band 95.40–96.20%.
`verify_3vo.py` check 3b passes. **Withdrawn — there is no 2.70pp leak in this
file.**

### What is actually wrong here: the soak tolerance is a rubber stamp

`verify_3vo.py:347`

```python
check("soak RTP within sampling tolerance of theory",
      0.80 <= soak_rtp <= 1.12, "%.2f%%" % (soak_rtp * 100))
```

An 80%–112% band. A floor paying **112%** passes. Observed soak values across
runs: 98.66% and 101.55% — both inside, neither near 95.81%. The comment
justifies the width by jackpot variance, but one GRAND (10000 stakes at 1 ppm)
does not move a 300k-spin mean by 16 points.

This is the check that is supposed to catch a paytable drift, and it cannot.

## 3. `verify_3vo.py` — 60/62, and both failures are verifier debt

The suite reports `RESULT: FAIL`. Neither failure is a product defect.

**Failure A — `three cabinets`**

```python
check("three cabinets", len(cat) == 3, ...)
```

`CATALOG` has **19** entries. The floor grew past three cabinets and the
assertion was never updated.

**Failure B — `all 20-line 5x3`**

```python
check("all 20-line 5x3", all(c["paylines"] == 20 and c["grid"] == "5x3" ...))
```

Six machines are **ways-mode by design**, so `paylines: 0` is correct:

| machine | ways_mode |
|---|---|
| orbital-dynasty | true |
| titan-forge | true |
| buffalo | true |
| 88-fortunes | true |
| siberian-storm | true |
| dancing-drums | true |

Grids are legitimately mixed: `5x3`, `5x4`, `6x5`.

The two checks assert a floor layout that no longer exists. Fix the assertions
to match intent — 19 cabinets, ways-mode machines exempt from the line count —
rather than reverting the floor.

## 4. Only-on-host, cannot be resolved from here

| Item | Why |
|---|---|
| `/opt/n3x/language_policy` (SEALED) | Path absent in sandbox; zero references anywhere in the repo. |
| 22 live pods | No `kubectl` in sandbox. |
| `n3xus-fabric-3vo` Service endpoints | Needs a live cluster. |
| `MINIKUBE_HOME=F:\.minikube` reality | Needs the host filesystem. |

These are collected by `n3xus-probe.sh`, which is read-only and applies nothing.
