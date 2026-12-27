source "$KP_ROOT/engine/lib.sh"
course shard.yaml <<'Y'
apiVersion: batch/v1
kind: Job
metadata:
  name: shard
  namespace: a02-batch
spec:
  completionMode: Indexed
  completions: 5
  parallelism: 2
  backoffLimit: 2
  activeDeadlineSeconds: 120
  ttlSecondsAfterFinished: 600
  podFailurePolicy:
    rules:
    - action: FailJob
      onExitCodes:
        containerName: main
        operator: In
        values: [42]
  template:
    spec:
      restartPolicy: Never
      containers:
      - name: main
        image: busybox:1.36
        command: ["sh", "-c", "echo shard $JOB_COMPLETION_INDEX"]
Y
k apply -f "$COURSE_DIR/shard.yaml"
k -n a02-batch wait job/shard --for=condition=complete --timeout=120s
k -n a02-batch logs -l job-name=shard --tail=-1 | sort > "$COURSE_DIR/out.txt"
