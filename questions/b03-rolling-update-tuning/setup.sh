source "$KP_ROOT/engine/lib.sh"
mkns b03-rollout
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api
  namespace: b03-rollout
spec:
  replicas: 4
  selector:
    matchLabels:
      app: api
  template:
    metadata:
      labels:
        app: api
    spec:
      containers:
      - name: api
        image: nginx:1.26-alpine
        ports:
        - containerPort: 80
Y
wait_deploy b03-rollout api
