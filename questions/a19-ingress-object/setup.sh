source "$KP_ROOT/engine/lib.sh"
mkns a19-shop
kapply <<'Y'
apiVersion: networking.k8s.io/v1
kind: IngressClass
metadata:
  name: a19-nginx
spec:
  controller: k8s.io/ingress-nginx
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: app-v1
  namespace: a19-shop
spec:
  replicas: 1
  selector:
    matchLabels: {app: app-v1}
  template:
    metadata:
      labels: {app: app-v1}
    spec:
      containers:
      - name: web
        image: nginx:1.27-alpine
        ports: [{containerPort: 80}]
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: app-v2
  namespace: a19-shop
spec:
  replicas: 1
  selector:
    matchLabels: {app: app-v2}
  template:
    metadata:
      labels: {app: app-v2}
    spec:
      containers:
      - name: web
        image: nginx:1.27-alpine
        ports: [{containerPort: 80}]
---
apiVersion: v1
kind: Service
metadata:
  name: app-v1
  namespace: a19-shop
spec:
  selector: {app: app-v1}
  ports:
  - {name: http, port: 80, targetPort: 80}
---
apiVersion: v1
kind: Service
metadata:
  name: app-v2
  namespace: a19-shop
spec:
  selector: {app: app-v2}
  ports:
  - {name: web, port: 8080, targetPort: 80}
Y
own ingressclass/a19-nginx
wait_deploy a19-shop app-v1
wait_deploy a19-shop app-v2
