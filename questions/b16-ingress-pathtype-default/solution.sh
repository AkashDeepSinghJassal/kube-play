source "$KP_ROOT/engine/lib.sh"
k -n b16-edge create secret tls portal-tls --cert="$COURSE_DIR/tls.crt" --key="$COURSE_DIR/tls.key"
course portal.yaml <<'Y'
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata: {name: portal, namespace: b16-edge}
spec:
  ingressClassName: b16-nginx
  defaultBackend:
    service: {name: fallback, port: {number: 80}}
  tls:
  - hosts: [api.example.test]
    secretName: portal-tls
  rules:
  - host: api.example.test
    http:
      paths:
      - {path: /v1, pathType: Prefix, backend: {service: {name: api-v1, port: {number: 80}}}}
      - {path: /health, pathType: Exact, backend: {service: {name: health, port: {number: 80}}}}
  - host: "*.example.test"
    http:
      paths:
      - {path: /, pathType: Prefix, backend: {service: {name: wild, port: {number: 80}}}}
Y
k apply -f "$COURSE_DIR/portal.yaml"
echo Prefix > "$COURSE_DIR/pathtype.txt"
