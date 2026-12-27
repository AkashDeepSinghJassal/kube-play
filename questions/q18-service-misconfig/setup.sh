source "$KP_ROOT/engine/lib.sh"
mkns q18-parking
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: barrier
  namespace: q18-parking
spec:
  replicas: 2
  selector:
    matchLabels:
      app: barrier
  template:
    metadata:
      labels:
        app: barrier
    spec:
      containers:
      - name: barrier
        image: nginx:1.27-alpine
        ports:
        - name: web
          containerPort: 80
---
apiVersion: v1
kind: Service
metadata:
  name: barrier
  namespace: q18-parking
spec:
  type: ClusterIP
  selector:
    app: barriers
  ports:
  - port: 9000
    targetPort: http
Y
wait_deploy q18-parking barrier
