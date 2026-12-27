source "$KP_ROOT/engine/lib.sh"
mkns a08-helm
helm repo add kp http://localhost:8879 --force-update >/dev/null
helm repo update kp >/dev/null
helm --kube-context "$KCTX" -n a08-helm install shop kp/webapp --version 1.0.0 \
  --set replicaCount=2 --set image.tag=1.26-alpine --wait --timeout 90s
helm --kube-context "$KCTX" -n a08-helm ls
