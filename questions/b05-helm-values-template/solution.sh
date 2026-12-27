source "$KP_ROOT/engine/lib.sh"
helm repo update kp >/dev/null
helm show values kp/webapp --version 1.1.0 > "$COURSE_DIR/values-default.yaml"
helm template preview kp/webapp --version 1.1.0 --set replicaCount=3 --set image.tag=1.27-alpine > "$COURSE_DIR/rendered.yaml"
course override.yaml <<'Y'
replicaCount: 2
service:
  type: ClusterIP
Y
helm --kube-context "$KCTX" -n b05-helm install blog kp/webapp --version 1.1.0 -f "$COURSE_DIR/override.yaml" --set image.tag=1.26-alpine --wait --timeout 90s
helm --kube-context "$KCTX" -n b05-helm get values blog > "$COURSE_DIR/user-values.txt"
