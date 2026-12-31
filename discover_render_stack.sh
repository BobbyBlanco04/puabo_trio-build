#!/usr/bin/env bash
# Read-only discovery of the local render stack. No writes, no network.
set -uo pipefail
say() { printf '%s\n' "$*"; }

say "== listening TCP ports =="
(ss -ltnp 2>/dev/null || netstat -ltnp 2>/dev/null) | head -60

say "== matching processes =="
ps -eo pid,comm,args 2>/dev/null \
  | grep -Ei '3ddi|olli|quantiniox|ark|pag|studios|render|blender|ffmpeg|godot|orin|n3x|v-studio' \
  | grep -v grep | head -40

say "== executables under /opt/n3x =="
find /opt/n3x -maxdepth 5 -type f -perm -u+x 2>/dev/null | head -100

say "== models (bounded) =="
timeout 20 find /opt/n3x /mnt/f/N3XUS /mnt/c/Users -maxdepth 6 \
  \( -iname '*.glb' -o -iname '*.gltf' -o -iname '*.fbx' -o -iname '*.vrm' -o -iname '*.blend' \) \
  2>/dev/null | head -40

say "== PATH renderers =="
for b in blender ffmpeg godot; do
  if command -v "$b" >/dev/null 2>&1; then say "$b: $(command -v "$b")"; else say "$b: MISSING"; fi
done

say "== local HTTP probes =="
for p in 3000 4000 5000 7000 8000 8080 8081 8088 8090 8765 8766 8791 9000 9090 50051; do
  if (exec 3<>/dev/tcp/127.0.0.1/$p) 2>/dev/null; then
    say "127.0.0.1:$p OPEN"
    exec 3>&- 3<&-
  fi
done
