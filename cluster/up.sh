#!/usr/bin/env bash
# Create the kube-play CKAD practice cluster (kind) + local registry + helm chart repo.
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD
NAME=${KP_CLUSTER:-ckad}
NODE_IMAGE=${KP_NODE_IMAGE:-kindest/node:v1.37.0}
REG_NAME=kind-registry
REG_PORT=5001
CHARTS_NAME=kp-charts
CHARTS_PORT=8879

docker info >/dev/null 2>&1 || { echo "Docker is not running. Start it first."; exit 1; }

# 1. local registry (localhost:5001 on your Mac, kind-registry:5000 inside the cluster network)
if [ "$(docker inspect -f '{{.State.Running}}' $REG_NAME 2>/dev/null || true)" != "true" ]; then
  docker rm -f $REG_NAME >/dev/null 2>&1 || true
  docker run -d --restart=unless-stopped -p "127.0.0.1:${REG_PORT}:5000" --network bridge --name $REG_NAME registry:2
fi

# 2. cluster
# read the whole list first: with pipefail, "kind | grep -q" can fail although the cluster exists
CLUSTERS=$(kind get clusters 2>/dev/null || true)
if ! grep -qx "$NAME" <<<"$CLUSTERS"; then
  kind create cluster --name "$NAME" --image "$NODE_IMAGE" --config cluster/kind-config.yaml --wait 120s
else
  echo "cluster $NAME already exists"
  for n in $(kind get nodes --name "$NAME"); do docker update --restart=on-failure:1 "$n" >/dev/null; docker start "$n" >/dev/null; done
fi
kubectl config use-context "kind-$NAME" >/dev/null
# after a stop, the API server needs a moment before it answers
echo "Waiting for the Kubernetes API..."
for i in $(seq 1 90); do
  kubectl --request-timeout=5s get --raw /readyz >/dev/null 2>&1 && break
  [ "$i" = 90 ] && { echo "The Kubernetes API did not come up. Try: docker logs ${NAME}-control-plane"; exit 1; }
  sleep 2
done
kubectl wait node --all --for=condition=Ready --timeout=120s >/dev/null

# 3. teach containerd on every node that localhost:5001 means the registry container
for node in $(kind get nodes --name "$NAME"); do
  docker exec "$node" mkdir -p "/etc/containerd/certs.d/localhost:${REG_PORT}"
  printf '[host."http://%s:5000"]\n' "$REG_NAME" | docker exec -i "$node" cp /dev/stdin "/etc/containerd/certs.d/localhost:${REG_PORT}/hosts.toml"
done
docker network connect kind $REG_NAME 2>/dev/null || true
kubectl apply -f - <<EOF
apiVersion: v1
kind: ConfigMap
metadata:
  name: local-registry-hosting
  namespace: kube-public
data:
  localRegistryHosting.v1: |
    host: "localhost:${REG_PORT}"
EOF

# 4. helm chart repo (static nginx serving charts/repo) on http://localhost:8879
"$ROOT/charts/build.sh"
if [ "$(docker inspect -f '{{.State.Running}}' $CHARTS_NAME 2>/dev/null || true)" != "true" ]; then
  docker rm -f $CHARTS_NAME >/dev/null 2>&1 || true
  docker run -d --restart=unless-stopped -p "127.0.0.1:${CHARTS_PORT}:80" -v "$ROOT/charts/repo:/usr/share/nginx/html:ro" --name $CHARTS_NAME nginx:1.27-alpine
fi

# 5. preload images so questions start fast (and avoid Docker Hub rate limits)
"$ROOT/cluster/preload.sh" || echo "(preload had problems; nodes will pull images themselves)"

# 6. probe pod used by verifiers for in-cluster HTTP checks
kubectl create ns kp-system --dry-run=client -o yaml | kubectl apply -f - >/dev/null
kubectl -n kp-system get pod probe >/dev/null 2>&1 || \
  kubectl -n kp-system run probe --image=nginx:1.27-alpine --restart=Always --command -- sleep infinity
kubectl -n kp-system wait pod/probe --for=condition=Ready --timeout=120s

echo
kubectl get nodes -o wide
echo
echo "Cluster ready. Context: kind-$NAME   Registry: localhost:${REG_PORT}   Charts: http://localhost:${CHARTS_PORT}"
