source "$KP_ROOT/engine/lib.sh"
mkns q03-photos
course resize.yaml <<'Y'
apiVersion: batch/v1
kind: Job
metadata:
  name: resize-photos
  namespace: q03-photos
spec:
  template:
    spec:
      restartPolicy: Always
      containers:
      - name: resizer
        image: busybox:1.36
        command: ["echo resized && sleep 2"]
Y
