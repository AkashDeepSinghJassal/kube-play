source "$KP_ROOT/engine/lib.sh"
N=m03-batch
kapply <<'Y'
apiVersion: v1
kind: PersistentVolumeClaim
metadata: {name: archive, namespace: m03-batch}
spec:
  accessModes: [ReadWriteOnce]
  storageClassName: standard
  resources: {requests: {storage: 100Mi}}
---
apiVersion: batch/v1
kind: CronJob
metadata: {name: snap, namespace: m03-batch}
spec:
  schedule: "*/1 * * * *"
  successfulJobsHistoryLimit: 2
  jobTemplate:
    spec:
      template:
        spec:
          restartPolicy: Never
          securityContext: {runAsUser: 1000, fsGroup: 2000, runAsNonRoot: true}
          containers:
          - name: snap
            image: busybox:1.36
            command: ["sh", "-c", "date >> /out/log"]
            volumeMounts: [{name: archive, mountPath: /out}]
          volumes:
          - name: archive
            persistentVolumeClaim: {claimName: archive}
Y
k -n $N create job snap-now --from=cronjob/snap
k -n $N wait job/snap-now --for=condition=complete --timeout=90s
course extra-pvc.yaml <<'Y'
apiVersion: v1
kind: PersistentVolumeClaim
metadata: {name: extra, namespace: m03-batch}
spec:
  accessModes: [ReadWriteOnce]
  storageClassName: standard
  resources: {requests: {storage: 50Mi}}
Y
k apply -f "$COURSE_DIR/extra-pvc.yaml" > "$COURSE_DIR/quota.txt" 2>&1 || true
kapply <<'Y'
apiVersion: v1
kind: Pod
metadata: {name: reader, namespace: m03-batch}
spec:
  containers:
  - name: reader
    image: busybox:1.36
    command: ["sleep", "1d"]
    volumeMounts: [{name: archive, mountPath: /out}]
  volumes:
  - name: archive
    persistentVolumeClaim: {claimName: archive}
Y
wait_pod $N reader
k -n $N exec reader -- cat /out/log > "$COURSE_DIR/log.txt"
