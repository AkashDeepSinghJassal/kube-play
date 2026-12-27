source "$KP_ROOT/engine/lib.sh"
mkns q15-status
kapply <<'Y'
apiVersion: v1
kind: ConfigMap
metadata:
  name: status-files
  namespace: q15-status
data:
  home.html: |
    <h1>All systems are running</h1>
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: status-page
  namespace: q15-status
spec:
  replicas: 1
  selector:
    matchLabels:
      app: status-page
  template:
    metadata:
      labels:
        app: status-page
    spec:
      terminationGracePeriodSeconds: 1
      containers:
      - name: status-page
        image: nginx:1.27-alpine
        env:
        - name: REGION
          value: eu
        volumeMounts:
        - name: files
          mountPath: /usr/share/nginx/html
      volumes:
      - name: files
        configMap:
          name: status-files
---
apiVersion: v1
kind: Service
metadata:
  name: status-page
  namespace: q15-status
spec:
  type: ClusterIP
  selector:
    app: status-page
  ports:
  - port: 80
    targetPort: 80
Y
wait_deploy q15-status status-page
