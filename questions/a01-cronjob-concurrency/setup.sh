source "$KP_ROOT/engine/lib.sh"
mkns a01-reports
kapply <<'Y'
apiVersion: batch/v1
kind: CronJob
metadata:
  name: old-report
  namespace: a01-reports
spec:
  schedule: "*/2 * * * *"
  jobTemplate:
    spec:
      template:
        spec:
          restartPolicy: OnFailure
          containers:
          - name: old-report
            image: busybox:1.36
            command: ["sh", "-c", "date; sleep 20"]
Y
