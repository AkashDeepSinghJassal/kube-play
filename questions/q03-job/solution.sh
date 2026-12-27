source "$KP_ROOT/engine/lib.sh"
cat > "$COURSE_DIR/resize.yaml" <<'Y'
apiVersion: batch/v1
kind: Job
metadata:
  name: resize-photos
  namespace: q03-photos
spec:
  completions: 6
  parallelism: 3
  activeDeadlineSeconds: 90
  backoffLimit: 1
  template:
    spec:
      restartPolicy: Never
      containers:
      - name: resizer
        image: busybox:1.36
        command: ["sh", "-c", "echo resized && sleep 2"]
Y
k apply -f "$COURSE_DIR/resize.yaml"
k -n q03-photos wait job/resize-photos --for=condition=Complete --timeout=90s
k -n q03-photos get pods -l job-name=resize-photos --field-selector=status.phase=Succeeded \
  -o jsonpath='{.items[0].metadata.name}' > "$COURSE_DIR/done-pod.txt"
