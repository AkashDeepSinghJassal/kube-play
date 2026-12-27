source "$KP_ROOT/engine/lib.sh"
mkns a06-shop
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop-stable
  namespace: a06-shop
spec:
  replicas: 4
  selector:
    matchLabels: {app: shop, track: stable}
  template:
    metadata:
      labels: {app: shop, track: stable}
    spec:
      containers:
      - name: nginx
        image: nginx:1.26-alpine
        ports:
        - containerPort: 80
        resources:
          requests: {cpu: 10m, memory: 16Mi}
---
apiVersion: v1
kind: Service
metadata:
  name: shop
  namespace: a06-shop
spec:
  selector:
    app: shop
  ports:
  - port: 80
    targetPort: 80
Y
wait_deploy a06-shop shop-stable
