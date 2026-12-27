source "$KP_ROOT/engine/lib.sh"
course scratch.yaml <<'Y'
apiVersion: v1
kind: Pod
metadata: {name: scratch, namespace: b01-scratch}
spec:
  containers:
  - name: writer
    image: busybox:1.36
    command: ["sh", "-c", "echo hello > /data/msg; sleep 3600"]
    volumeMounts:
    - {name: shared, mountPath: /data}
    - {name: fast, mountPath: /fast}
  - name: reader
    image: busybox:1.36
    command: ["sleep", "3600"]
    volumeMounts:
    - {name: shared, mountPath: /data}
  volumes:
  - name: shared
    emptyDir: {sizeLimit: 50Mi}
  - name: fast
    emptyDir: {medium: Memory, sizeLimit: 16Mi}
Y
k -n b01-scratch delete pod scratch --ignore-not-found --force --grace-period=0 >/dev/null
k apply -f "$COURSE_DIR/scratch.yaml"
wait_pod b01-scratch scratch 120s
k -n b01-scratch exec scratch -c reader -- cat /data/msg > "$COURSE_DIR/msg.txt"
