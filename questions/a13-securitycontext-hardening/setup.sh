source "$KP_ROOT/engine/lib.sh"
mkns a13-lock
kapply <<'Y'
apiVersion: v1
kind: ConfigMap
metadata:
  name: nginx-conf
  namespace: a13-lock
data:
  nginx.conf: |
    worker_processes 1;
    pid /tmp/nginx.pid;
    error_log /dev/stderr warn;
    events { worker_connections 64; }
    http {
      access_log /dev/stdout;
      client_body_temp_path /tmp/client_temp;
      proxy_temp_path       /tmp/proxy_temp;
      fastcgi_temp_path     /tmp/fastcgi_temp;
      uwsgi_temp_path       /tmp/uwsgi_temp;
      scgi_temp_path        /tmp/scgi_temp;
      server {
        listen 8080;
        location / {
          default_type text/plain;
          return 200 "locked ok\n";
        }
      }
    }
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: locked
  namespace: a13-lock
spec:
  replicas: 1
  selector:
    matchLabels:
      app: locked
  template:
    metadata:
      labels:
        app: locked
    spec:
      containers:
      - name: web
        image: nginx:1.27-alpine
        ports:
        - containerPort: 80
Y
wait_deploy a13-lock locked 90s
