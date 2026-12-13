# N3XUS ULTRA

22-module PUABO:TRIO implementation with 55-45-17 handshake, Merkle kernel seal,
and QHPC contracts. Honest capability labels (see SPEC.md).

Run:
  python3 -m n3xus.selftest
  python3 -m n3xus.qhpc_emit
  python3 -m n3xus.qhpc_adapter list | target | run <module> --sample
  python3 -m n3xus.kernel_lock build --root . --out /tmp/seal.json
  python3 deploy/cuda/detect.py
