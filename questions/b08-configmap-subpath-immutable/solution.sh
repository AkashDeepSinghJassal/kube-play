source "$KP_ROOT/engine/lib.sh"
course site-v2.yaml <<'Y'
apiVersion: v1
kind: ConfigMap
metadata:
  name: site-v2
  namespace: b08-site
immutable: true
data:
  default.conf: |
    server {
      listen 8080;
      location / { root /usr/share/nginx/html; index index.html; }
    }
Y
k apply -f "$COURSE_DIR/site-v2.yaml"
k -n b08-site patch deploy site --type=json -p '[
 {"op":"replace","path":"/spec/template/spec/volumes","value":[{"name":"conf","configMap":{"name":"site-v2"}},{"name":"index","configMap":{"name":"site-index"}}]},
 {"op":"add","path":"/spec/template/spec/containers/0/volumeMounts/-","value":{"name":"index","mountPath":"/usr/share/nginx/html/index.html","subPath":"index.html"}}]'
wait_deploy b08-site site
