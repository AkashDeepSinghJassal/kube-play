source "$KP_ROOT/engine/lib.sh"
mkns a11-probes
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: slow
  namespace: a11-probes
spec:
  replicas: 2
  selector:
    matchLabels:
      app: slow
  template:
    metadata:
      labels:
        app: slow
    spec:
      containers:
      - name: web
        image: nginx:1.27-alpine
        command: ["sh", "-c", "sleep 30; touch /tmp/started; exec nginx -g 'daemon off;'"]
        ports:
        - containerPort: 80
        livenessProbe:
          httpGet:
            path: /
            port: 80
          initialDelaySeconds: 5
          periodSeconds: 5
          failureThreshold: 2
Y
