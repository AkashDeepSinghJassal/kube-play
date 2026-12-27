source "$KP_ROOT/engine/lib.sh"
mkns q23-entrance
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: badge-printer
  namespace: q23-entrance
spec:
  replicas: 2
  selector:
    matchLabels:
      app: badge-printer
  template:
    metadata:
      labels:
        app: badge-printer
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: badge-printer
        image: httpd:2.4-alpine
        ports:
        - containerPort: 80
        livenessProbe:
          httpGet:
            path: /healthz
            port: 80
          periodSeconds: 2
          failureThreshold: 2
Y
# the Pods restart all the time, so a finished rollout is not required here
wait_deploy q23-entrance badge-printer 60s || true
