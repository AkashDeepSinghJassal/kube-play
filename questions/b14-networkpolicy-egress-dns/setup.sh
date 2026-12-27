source "$KP_ROOT/engine/lib.sh"
mkns b14-egress
rm -f "$COURSE_DIR/np.yaml"
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata: {name: client, namespace: b14-egress}
spec:
  replicas: 1
  selector: {matchLabels: {app: client}}
  template:
    metadata: {labels: {app: client}}
    spec:
      containers:
      - {name: c, image: "busybox:1.36", command: ["sleep", "1d"]}
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: db, namespace: b14-egress}
spec:
  replicas: 1
  selector: {matchLabels: {app: db}}
  template:
    metadata: {labels: {app: db}}
    spec:
      containers:
      - {name: nginx, image: "nginx:1.27-alpine", ports: [{containerPort: 80}]}
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: cache, namespace: b14-egress}
spec:
  replicas: 1
  selector: {matchLabels: {app: cache}}
  template:
    metadata: {labels: {app: cache}}
    spec:
      containers:
      - {name: nginx, image: "nginx:1.27-alpine", ports: [{containerPort: 80}]}
---
apiVersion: v1
kind: Pod
metadata: {name: intruder, namespace: b14-egress, labels: {app: intruder}}
spec:
  containers:
  - {name: c, image: "busybox:1.36", command: ["sleep", "1d"]}
---
apiVersion: v1
kind: Service
metadata: {name: db, namespace: b14-egress}
spec:
  selector: {app: db}
  ports: [{port: 80, targetPort: 80}]
---
apiVersion: v1
kind: Service
metadata: {name: cache, namespace: b14-egress}
spec:
  selector: {app: cache}
  ports: [{port: 80, targetPort: 80}]
Y
for d in client db cache; do wait_deploy b14-egress $d; done
wait_pod b14-egress intruder
