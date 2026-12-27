source "$KP_ROOT/engine/lib.sh"
k -n a18-shop patch svc api --type=json -p '[{"op":"replace","path":"/spec/selector","value":{"app":"api"}},{"op":"replace","path":"/spec/ports/0/targetPort","value":80}]'
k -n a18-shop patch deploy api --type=json -p '[{"op":"replace","path":"/spec/template/spec/containers/0/readinessProbe/httpGet/path","value":"/"}]'
wait_deploy a18-shop api
kapply <<'Y'
apiVersion: v1
kind: Service
metadata: {name: api-np, namespace: a18-shop}
spec:
  type: NodePort
  selector: {app: api}
  ports: [{port: 80, targetPort: 80, nodePort: 30280}]
---
apiVersion: v1
kind: Service
metadata: {name: api-hl, namespace: a18-shop}
spec:
  clusterIP: None
  selector: {app: api}
  ports: [{port: 80, targetPort: 80}]
Y
sleep 3
k -n a18-shop exec client -- wget -qO- -T 3 http://api > "$COURSE_DIR/out.txt"
echo api.a18-shop.svc.cluster.local > "$COURSE_DIR/fqdn.txt"
{ k -n a18-shop exec client -- nslookup api-hl || true; } | awk '/^Name:/{f=1} f && /^Address/' | wc -l | tr -d ' ' > "$COURSE_DIR/hl-count.txt"
