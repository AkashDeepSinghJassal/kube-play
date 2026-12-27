source "$KP_ROOT/engine/lib.sh"
mkns b13-policy b13-free
k label ns b13-policy b13=guarded --overwrite >/dev/null
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ok
  namespace: b13-policy
spec:
  replicas: 2
  selector:
    matchLabels: {app: ok}
  template:
    metadata:
      labels: {app: ok}
    spec:
      containers:
      - name: ok
        image: nginx:1.27-alpine
        ports: [{containerPort: 80}]
Y
wait_deploy b13-policy ok
