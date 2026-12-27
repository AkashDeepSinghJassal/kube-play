source "$KP_ROOT/engine/lib.sh"
N=a10-triage
# Pod specs are immutable: recreate the three broken Pods with fixes
k -n $N delete pod p1 p2 p3 --wait=true
kapply <<'Y'
apiVersion: v1
kind: Pod
metadata:
  name: p1
  namespace: a10-triage
spec:
  containers:
  - name: app
    image: busybox:1.36
    command: ["sh", "-c", "if [ -z \"$MODE\" ]; then echo 'fatal: MODE is not set' >&2; exit 1; fi; echo starting in $MODE mode; sleep 3600"]
    env:
    - name: MODE
      valueFrom:
        configMapKeyRef:
          name: p1-cfg
          key: MODE
---
apiVersion: v1
kind: Pod
metadata:
  name: p2
  namespace: a10-triage
spec:
  containers:
  - name: web
    image: nginx:1.27-alpine
---
apiVersion: v1
kind: Pod
metadata:
  name: p3
  namespace: a10-triage
spec:
  containers:
  - name: app
    image: busybox:1.36
    command: ["sleep", "3600"]
    resources:
      requests:
        cpu: 100m
        memory: 16Mi
Y
cat > "$COURSE_DIR/causes.txt" <<'Y'
p1=config
p2=image
p3=resources
Y
k -n $N debug ok --image=busybox:1.36 -i -q -- wget -qO- http://localhost > "$COURSE_DIR/debug.txt"
k -n $N wait pod/p1 pod/p2 pod/p3 --for=condition=Ready --timeout=90s
