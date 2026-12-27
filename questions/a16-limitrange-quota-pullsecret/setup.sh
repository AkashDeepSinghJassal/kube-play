source "$KP_ROOT/engine/lib.sh"
mkns a16-quota
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: hungry
  namespace: a16-quota
spec:
  replicas: 1
  selector:
    matchLabels: {app: hungry}
  template:
    metadata:
      labels: {app: hungry}
    spec:
      containers:
      - name: web
        image: nginx:1.27-alpine
Y
wait_deploy a16-quota hungry
