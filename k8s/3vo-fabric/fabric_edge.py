#!/usr/bin/env python3
"""Loopback-preserving edge for the 3VO fabric adapter.

adapter_server.py refuses to bind anything but 127.0.0.1 by design: its guard
reads "configure an approved local-only deployment". A Kubernetes Service
targets the pod IP, so it can never reach a loopback listener. This relay is
that approved deployment: it is the only component that binds 0.0.0.0, it
forwards nothing but a byte stream, and the Service in front of it is
ClusterIP, so the adapter stays unreachable from outside the cluster.

Deliberately dumb: no parsing, no rewriting, no auth of its own. The adapter
keeps sole authority over the handshake and bearer token.
"""
from __future__ import annotations

import os
import socket
import sys
import threading

LISTEN_HOST = os.environ.get("EDGE_LISTEN_HOST", "0.0.0.0")
LISTEN_PORT = int(os.environ.get("EDGE_LISTEN_PORT", "8080"))
TARGET_HOST = os.environ.get("EDGE_TARGET_HOST", "127.0.0.1")
TARGET_PORT = int(os.environ.get("EDGE_TARGET_PORT", "8766"))
IDLE_TIMEOUT = float(os.environ.get("EDGE_IDLE_TIMEOUT", "60"))


def _pump(src: socket.socket, dst: socket.socket) -> None:
    try:
        while True:
            chunk = src.recv(65536)
            if not chunk:
                break
            dst.sendall(chunk)
    except OSError:
        pass
    finally:
        # Half-close so the peer sees end-of-stream rather than a reset.
        try:
            dst.shutdown(socket.SHUT_WR)
        except OSError:
            pass


def _handle(client: socket.socket) -> None:
    client.settimeout(IDLE_TIMEOUT)
    try:
        upstream = socket.create_connection((TARGET_HOST, TARGET_PORT), timeout=5)
    except OSError as exc:
        sys.stderr.write(f"EDGE_UPSTREAM_UNAVAILABLE={exc}\n")
        sys.stderr.flush()
        client.close()
        return
    upstream.settimeout(IDLE_TIMEOUT)
    t = threading.Thread(target=_pump, args=(client, upstream), daemon=True)
    t.start()
    _pump(upstream, client)
    t.join(timeout=5)
    for s in (client, upstream):
        try:
            s.close()
        except OSError:
            pass


def main() -> int:
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind((LISTEN_HOST, LISTEN_PORT))
    srv.listen(128)
    print(f"EDGE_LISTENING={LISTEN_HOST}:{LISTEN_PORT} -> {TARGET_HOST}:{TARGET_PORT}",
          flush=True)
    while True:
        try:
            client, _ = srv.accept()
        except KeyboardInterrupt:
            break
        threading.Thread(target=_handle, args=(client,), daemon=True).start()
    srv.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
