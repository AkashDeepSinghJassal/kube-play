#!/usr/bin/env bash
# Pull the images questions use and load them into the kind nodes.
set -uo pipefail
cd "$(dirname "$0")"
NAME=${KP_CLUSTER:-ckad}
grep -v '^#' images.txt | while read -r img; do
  [ -z "$img" ] && continue
  if docker exec "$NAME-control-plane" crictl inspecti "$img" >/dev/null 2>&1; then
    echo "✔ $img (already on nodes)"; continue
  fi
  echo "→ $img"
  docker pull -q "$img" >/dev/null || { echo "  pull failed: $img"; continue; }
  # docker save | ctr import works even with Docker Desktop's containerd image store
  for node in $(kind get nodes --name "$NAME"); do
    docker save "$img" | docker exec -i "$node" ctr -n k8s.io images import --all-platforms - >/dev/null 2>&1 \
      || docker save "$img" | docker exec -i "$node" ctr -n k8s.io images import - >/dev/null 2>&1 \
      || echo "  load into $node failed: $img"
  done
done
