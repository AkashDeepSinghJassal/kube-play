source "$KP_ROOT/engine/lib.sh"
mkns b08-site
rm -f "$COURSE_DIR/site-v2.yaml"
kapply <<'Y'
apiVersion: v1
kind: ConfigMap
metadata: {name: site-v1, namespace: b08-site}
immutable: true
data:
  default.conf: |
    server {
      listen 8081;
      location / { root /usr/share/nginx/html; index index.html; }
    }
---
apiVersion: v1
kind: ConfigMap
metadata: {name: site-index, namespace: b08-site}
data:
  index.html: "hello b08\n"
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: site, namespace: b08-site}
spec:
  replicas: 1
  selector:
    matchLabels: {app: site}
  template:
    metadata:
      labels: {app: site}
    spec:
      containers:
      - name: nginx
        image: nginx:1.27-alpine
        ports:
        - containerPort: 8081
        volumeMounts:
        - {name: conf, mountPath: /etc/nginx/conf.d/default.conf, subPath: default.conf}
      volumes:
      - name: conf
        configMap: {name: site-v1}
---
apiVersion: v1
kind: Service
metadata: {name: site, namespace: b08-site}
spec:
  selector: {app: site}
  ports:
  - {port: 8080, targetPort: 8080}
Y
wait_deploy b08-site site
