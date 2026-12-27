source "$KP_ROOT/engine/lib.sh"
mkns b15-svc
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop
  namespace: b15-svc
spec:
  replicas: 3
  selector:
    matchLabels:
      app: shop
  template:
    metadata:
      labels:
        app: shop
    spec:
      containers:
      - name: shop
        image: nginx:1.27-alpine
        ports:
        - name: web
          containerPort: 80
Y
wait_deploy b15-svc shop
