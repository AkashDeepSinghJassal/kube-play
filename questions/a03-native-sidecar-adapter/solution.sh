source "$KP_ROOT/engine/lib.sh"
course app.yaml <<'Y'
apiVersion: v1
kind: Pod
metadata:
  name: app
  namespace: a03-orbit
spec:
  volumes:
  - name: logs
    emptyDir: {}
  initContainers:
  - name: prep
    image: busybox:1.36
    command: ["sh", "-c", "echo ready > /logs/init.txt"]
    volumeMounts: [{name: logs, mountPath: /logs}]
  - name: log-adapter
    image: busybox:1.36
    restartPolicy: Always
    command:
    - sh
    - -c
    - |
      touch /logs/raw.log
      tail -n +1 -F /logs/raw.log | while read l; do echo "{\"line\":\"$l\"}" >> /logs/json.log; done
    volumeMounts: [{name: logs, mountPath: /logs}]
  containers:
  - name: writer
    image: busybox:1.36
    command: ["sh", "-c", "while true; do echo \"event $(date +%s)\" >> /logs/raw.log; sleep 2; done"]
    volumeMounts: [{name: logs, mountPath: /logs}]
Y
k apply -f "$COURSE_DIR/app.yaml"
wait_pod a03-orbit app 90s
sleep 6
