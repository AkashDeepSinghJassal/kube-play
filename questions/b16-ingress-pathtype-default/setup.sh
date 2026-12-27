source "$KP_ROOT/engine/lib.sh"
mkns b16-edge
rm -f "$COURSE_DIR/portal.yaml" "$COURSE_DIR/pathtype.txt"
openssl req -x509 -newkey rsa:2048 -nodes -days 30 -subj "/CN=api.example.test" \
  -keyout "$COURSE_DIR/tls.key" -out "$COURSE_DIR/tls.crt" >/dev/null 2>&1
kapply <<'Y'
apiVersion: networking.k8s.io/v1
kind: IngressClass
metadata:
  name: b16-nginx
spec:
  controller: k8s.io/ingress-nginx
Y
own ingressclass/b16-nginx
for n in api-v1 health wild fallback; do
  k -n b16-edge create deployment "$n" --image=nginx:1.27-alpine --port=80 --dry-run=client -o yaml | kapply
  k -n b16-edge create service clusterip "$n" --tcp=80:80 --dry-run=client -o yaml | kapply
done
for n in api-v1 health wild fallback; do wait_deploy b16-edge "$n" 90s; done
