source "$KP_ROOT/engine/lib.sh"
mkns a18-shop
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api
  namespace: a18-shop
spec:
  replicas: 2
  selector:
    matchLabels: {app: api}
  template:
    metadata:
      labels: {app: api}
    spec:
      containers:
      - name: httpd
        image: httpd:2.4-alpine
        ports:
        - containerPort: 80
        readinessProbe:
          httpGet: {path: /healthz, port: 80}
          initialDelaySeconds: 2
          periodSeconds: 3
---
apiVersion: v1
kind: Service
metadata:
  name: api
  namespace: a18-shop
spec:
  selector: {app: apii}
  ports:
  - port: 80
    targetPort: 8080
---
apiVersion: v1
kind: Pod
metadata:
  name: client
  namespace: a18-shop
spec:
  containers:
  - name: client
    image: busybox:1.36
    command: ["sleep", "1d"]
Y
wait_pod a18-shop client
