source "$KP_ROOT/engine/lib.sh"
mkns b12-scale
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: worker
  namespace: b12-scale
spec:
  replicas: 2
  selector:
    matchLabels: {app: worker}
  template:
    metadata:
      labels: {app: worker}
    spec:
      containers:
      - name: worker
        image: nginx:1.27-alpine
        ports: [{containerPort: 80}]
---
apiVersion: v1
kind: Pod
metadata:
  name: qos-1
  namespace: b12-scale
spec:
  containers:
  - name: qos-1
    image: busybox:1.36
    command: ["sleep", "3600"]
    resources:
      requests: {cpu: 50m, memory: 32Mi}
---
apiVersion: v1
kind: Pod
metadata:
  name: qos-2
  namespace: b12-scale
spec:
  containers:
  - name: qos-2
    image: busybox:1.36
    command: ["sleep", "3600"]
    resources:
      requests: {cpu: 50m, memory: 32Mi}
      limits: {cpu: 100m, memory: 64Mi}
---
apiVersion: v1
kind: Pod
metadata:
  name: qos-3
  namespace: b12-scale
spec:
  containers:
  - name: qos-3
    image: busybox:1.36
    command: ["sleep", "3600"]
Y
wait_deploy b12-scale worker
k -n b12-scale wait pod/qos-1 pod/qos-2 pod/qos-3 --for=condition=Ready --timeout=90s
