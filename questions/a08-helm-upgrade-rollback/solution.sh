source "$KP_ROOT/engine/lib.sh"
H() { helm --kube-context "$KCTX" -n a08-helm "$@"; }
helm repo update kp >/dev/null
course prod-values.yaml <<'Y'
service:
  type: NodePort
Y
H upgrade shop kp/webapp --version 1.2.0 -f "$COURSE_DIR/prod-values.yaml" --reuse-values --wait --timeout 90s
H rollback shop 1 --wait --timeout 90s
H history shop > "$COURSE_DIR/history.txt"
H history shop -o json | python3 -c 'import json,sys; print([r["chart"] for r in json.load(sys.stdin) if r["revision"]==2][0].split("-")[-1])' > "$COURSE_DIR/rev2-chart.txt"
