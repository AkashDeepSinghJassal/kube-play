#!/usr/bin/env bash
# Open one Linux terminal session for the dashboard. Usage: terminal.sh <container-name>
# Builds the image on first use. Falls back to your own shell when Docker is not available.
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
NAME=$1
CTX="kind-${KP_CLUSTER:-ckad}"
KP_UID=1000; SOCK_GROUP=0
if [ "$(uname)" = Linux ]; then   # no Docker Desktop in between: real user ids and socket permissions count
  [ "$(id -u)" -ge 1000 ] && KP_UID=$(id -u)
  SOCK_GROUP=$(stat -c %g /var/run/docker.sock 2>/dev/null || echo 0)
fi
IMAGE="kube-play/terminal:$( (cat cluster/terminal/*; echo "$KP_UID") | cksum | cut -d' ' -f1)"

own_shell() { echo "$1 Using your own shell instead."; printf '\033]777;kp-ready\007'; exec "${SHELL:-/bin/bash}" -l; }

docker info >/dev/null 2>&1 || own_shell "Docker is not running."
if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
  echo "Building the Linux terminal (first time only, about a minute)..."
  docker build --build-arg "KP_UID=$KP_UID" -t "$IMAGE" cluster/terminal || own_shell "The Linux terminal could not be built."
fi

# only the practice cluster's credentials, never the rest of ~/.kube/config
KC="$ROOT/data/terminal-kubeconfig"
mkdir -p data course
(umask 077; kubectl config view --minify --flatten --context "$CTX" > "$KC.$$" \
  && kubectl --kubeconfig "$KC.$$" config set-context --current --namespace=default >/dev/null && mv "$KC.$$" "$KC") \
  || own_shell "Context $CTX was not found."

# Host network: the cluster, registry and Helm repo keep the same localhost addresses as on the Mac.
# course/ is mounted at the same path, so the paths in the questions work as they are.
clear
exec docker run --rm -it --init --name "$NAME" --label "kube-play-terminal=${KP_TERM_OWNER:-none}" --hostname ckad --add-host ckad:127.0.0.1 --network host \
  --group-add "$SOCK_GROUP" -e TERM=xterm-256color -v "$KC:/run/kubeconfig:ro" -v "$ROOT/course:$ROOT/course" \
  -v /var/run/docker.sock:/var/run/docker.sock -w "$ROOT/course" "$IMAGE"
