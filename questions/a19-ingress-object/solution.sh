source "$KP_ROOT/engine/lib.sh"
openssl req -x509 -nodes -newkey rsa:2048 -days 365 -keyout "$COURSE_DIR/tls.key" -out "$COURSE_DIR/tls.crt" \
  -subj "/CN=shop.example.test" 2>/dev/null
k -n a19-shop create secret tls shop-tls --cert="$COURSE_DIR/tls.crt" --key="$COURSE_DIR/tls.key"
kapply <<'Y'
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: shop
  namespace: a19-shop
  annotations:
    nginx.ingress.kubernetes.io/rewrite-target: /
spec:
  ingressClassName: a19-nginx
  tls:
  - hosts: [shop.example.test]
    secretName: shop-tls
  rules:
  - host: shop.example.test
    http:
      paths:
      - {path: /, pathType: Prefix, backend: {service: {name: app-v1, port: {number: 80}}}}
      - {path: /v2, pathType: Prefix, backend: {service: {name: app-v2, port: {number: 8080}}}}
      - {path: /status, pathType: Exact, backend: {service: {name: app-v2, port: {number: 8080}}}}
Y
k -n a19-shop describe ingress shop > "$COURSE_DIR/describe.txt"
