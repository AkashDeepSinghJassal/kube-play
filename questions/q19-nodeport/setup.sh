source "$KP_ROOT/engine/lib.sh"
mkns q19-radio
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: live
  namespace: q19-radio
spec:
  replicas: 1
  selector:
    matchLabels: {app: live}
  template:
    metadata:
      labels: {app: live}
    spec:
      containers:
      - name: live
        image: httpd:2.4-alpine
        ports:
        - name: http
          containerPort: 80
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: archive
  namespace: q19-radio
spec:
  replicas: 1
  selector:
    matchLabels: {app: archive}
  template:
    metadata:
      labels: {app: archive}
    spec:
      containers:
      - name: archive
        image: nginx:1.27-alpine
        ports:
        - containerPort: 80
Y
wait_deploy q19-radio live
wait_deploy q19-radio archive
