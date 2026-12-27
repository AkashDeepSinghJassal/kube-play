source "$KP_ROOT/engine/lib.sh"
mkns b01-scratch
k -n b01-scratch delete pod scratch --ignore-not-found --force --grace-period=0 >/dev/null 2>&1 || true
rm -f "$COURSE_DIR/msg.txt"
course scratch.yaml <<'Y'
apiVersion: v1
kind: Pod
metadata:
  name: scratch
  namespace: b01-scratch
spec:
  containers:
  - name: writer
    image: busybox:1.36
    command: ["sleep", "3600"]
  # TODO: add the reader container, the two emptyDir volumes and the mounts
Y
