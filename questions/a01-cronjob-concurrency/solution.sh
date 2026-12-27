source "$KP_ROOT/engine/lib.sh"
kapply <<'Y'
apiVersion: batch/v1
kind: CronJob
metadata:
  name: report
  namespace: a01-reports
spec:
  schedule: "*/2 * * * *"
  concurrencyPolicy: Forbid
  successfulJobsHistoryLimit: 2
  failedJobsHistoryLimit: 1
  startingDeadlineSeconds: 60
  jobTemplate:
    spec:
      template:
        spec:
          restartPolicy: OnFailure
          containers:
          - name: report
            image: busybox:1.36
            command: ["/bin/sh", "-c", "date; sleep 90"]
Y
k -n a01-reports create job report-manual --from=cronjob/report
for i in $(seq 1 30); do
  P=$(k -n a01-reports get pods -l job-name=report-manual -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || true)
  [ -n "$P" ] && break; sleep 1
done
echo "$P" > "$COURSE_DIR/pod.txt"
k -n a01-reports patch cronjob report -p '{"spec":{"suspend":true}}'
k -n a01-reports patch cronjob old-report -p '{"spec":{"suspend":true}}'
