# N3XUS ULTRA - Specification

Protocol N3XUS-MACHINE-WEB-V22.0 | Handshake 55-45-17 | Split 80/20 | additive-only.

## Capability labels
REAL (logic/physics, tested) | REAL_CPU_FALLBACK (GPU is target) | SIMULATED (hardware model)
| COMMITMENT (hash commitment, NOT ZK) | REAL_VERIFY_SIMULATED_DEPLOY | REAL_LOOPBACK | REAL_CHECK

## 22 modules
Layer1: DER-AGGREGATOR, COMPUTE-SHAPER, BESS-BUFFER, GRID-SETTLE (REAL)
Layer2: VSERVER-UPGRADE, CXL-FABRIC, PHOTONIC-BUS, EXASCALE-SCHED (SIMULATED); GPU-SUPERGRID (REAL_CPU_FALLBACK)
Layer3: ONTOLOGY-DAG, AIP-LOCAL, GOTHAM-SPATIAL (REAL); APOLLO-WASM (REAL_VERIFY_SIMULATED_DEPLOY)
Layer4: VAULT-IPLD, CHRONO-LOG, PULSE-K3S, ORBIT-SIM, WELL-KNOWN, v-COS (REAL); ZK-GATE (COMMITMENT); MESH-RTC (REAL_LOOPBACK); AEGIS-PATCH (REAL_CHECK)

## Handshake 55-45-17 (concrete)
token = base64url(claims).hex(HMAC-SHA512(key, body)); claims require creator=55, protocol=45,
sum=100, gate=17, exp>now. Key: N3X_HANDSHAKE_KEY.

## Not delivered here
No GPU/Jetson execution on the build host; no FIPS-203; ZK-GATE is a commitment; no live deploy.
