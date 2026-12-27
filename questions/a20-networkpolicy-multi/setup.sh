source "$KP_ROOT/engine/lib.sh"
mkns a20-np a20-clients
k label ns a20-clients purpose=clients --overwrite >/dev/null
kapply <<'Y'
apiVersion: v1
kind: Pod
metadata: {name: frontend, namespace: a20-np, labels: {tier: frontend}}
spec:
  containers:
  - {name: web, image: "nginx:1.27-alpine"}
---
apiVersion: v1
kind: Pod
metadata: {name: backend, namespace: a20-np, labels: {tier: backend}}
spec:
  containers:
  - {name: web, image: "nginx:1.27-alpine"}
---
apiVersion: v1
kind: Pod
metadata: {name: db, namespace: a20-np, labels: {tier: db}}
spec:
  containers:
  - {name: web, image: "nginx:1.27-alpine"}
---
apiVersion: v1
kind: Pod
metadata: {name: tester, namespace: a20-np, labels: {tier: other}}
spec:
  containers:
  - {name: t, image: "busybox:1.36", command: ["sleep", "1d"]}
---
apiVersion: v1
kind: Pod
metadata: {name: client, namespace: a20-clients, labels: {app: client}}
spec:
  containers:
  - {name: c, image: "busybox:1.36", command: ["sleep", "1d"]}
---
apiVersion: v1
kind: Service
metadata: {name: frontend, namespace: a20-np}
spec:
  selector: {tier: frontend}
  ports: [{port: 80}]
---
apiVersion: v1
kind: Service
metadata: {name: backend, namespace: a20-np}
spec:
  selector: {tier: backend}
  ports: [{port: 80}]
---
apiVersion: v1
kind: Service
metadata: {name: db, namespace: a20-np}
spec:
  selector: {tier: db}
  ports: [{port: 80}]
Y
for p in frontend backend db tester; do wait_pod a20-np $p; done
wait_pod a20-clients client
