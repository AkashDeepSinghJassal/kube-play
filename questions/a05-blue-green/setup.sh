source "$KP_ROOT/engine/lib.sh"
mkns a05-bluegreen
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web-blue
  namespace: a05-bluegreen
spec:
  replicas: 2
  selector:
    matchLabels: {app: web, version: blue}
  template:
    metadata:
      labels: {app: web, version: blue}
    spec:
      containers:
      - name: nginx
        image: nginx:1.26-alpine
        ports: [{containerPort: 80}]
        readinessProbe: {httpGet: {path: /, port: 80}, periodSeconds: 2}
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web-green
  namespace: a05-bluegreen
spec:
  replicas: 1
  selector:
    matchLabels: {app: web, version: green}
  template:
    metadata:
      labels: {app: web, version: green}
    spec:
      containers:
      - name: nginx
        image: nginx:1.27-alpine
        ports: [{containerPort: 80}]
        readinessProbe: {httpGet: {path: /, port: 80}, periodSeconds: 2}
---
apiVersion: v1
kind: Service
metadata:
  name: web
  namespace: a05-bluegreen
spec:
  selector: {app: web, version: blue}
  ports:
  - {port: 80, targetPort: 80}
Y
wait_deploy a05-bluegreen web-blue
wait_deploy a05-bluegreen web-green
