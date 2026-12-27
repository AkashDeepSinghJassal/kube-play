source "$KP_ROOT/engine/lib.sh"
mkns a10-triage
kapply <<'Y'
apiVersion: v1
kind: ConfigMap
metadata:
  name: p1-cfg
  namespace: a10-triage
data:
  MODE: batch
---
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
---
apiVersion: v1
kind: Pod
metadata:
  name: p2
  namespace: a10-triage
spec:
  containers:
  - name: web
    image: nginx:1.27-alpnie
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
        cpu: "100"
        memory: 16Mi
---
apiVersion: v1
kind: Pod
metadata:
  name: ok
  namespace: a10-triage
spec:
  containers:
  - name: web
    image: nginx:1.27-alpine
Y
wait_pod a10-triage ok 90s
