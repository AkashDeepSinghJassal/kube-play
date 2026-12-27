source "$KP_ROOT/engine/lib.sh"
mkns m04-nodes
rm -f "$COURSE_DIR/qos.txt"
# node label is shared cluster state: exactly one worker carries it (reset.sh removes it)
k label node --all m04-role- >/dev/null 2>&1 || true
k label node ckad-worker m04-role=cache --overwrite
kapply <<'Y'
apiVersion: v1
kind: LimitRange
metadata: {name: defaults, namespace: m04-nodes}
spec:
  limits:
  - type: Container
    defaultRequest: {cpu: 50m}
    default: {cpu: 100m}
Y
