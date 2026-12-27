source "$KP_ROOT/engine/lib.sh"
mkns q06-bakery
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: oven
  namespace: q06-bakery
spec:
  replicas: 2
  selector:
    matchLabels: {app: oven}
  template:
    metadata:
      labels: {app: oven}
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: oven
        image: nginx:1.27-alpine
        command: ["sh", "-c", "(sleep 8; echo warm > /usr/share/nginx/html/warm) & exec nginx -g 'daemon off;'"]
        ports:
        - containerPort: 80
---
apiVersion: v1
kind: Service
metadata:
  name: oven
  namespace: q06-bakery
spec:
  selector: {app: oven}
  ports:
  - port: 80
    targetPort: 80
Y
wait_deploy q06-bakery oven
