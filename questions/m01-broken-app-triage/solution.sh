source "$KP_ROOT/engine/lib.sh"
k -n m01-triage patch deploy portal --type=json -p '[
 {"op":"replace","path":"/spec/template/spec/containers/0/env/0/valueFrom/configMapKeyRef/key","value":"LEVEL"},
 {"op":"replace","path":"/spec/template/spec/containers/0/readinessProbe/httpGet/path","value":"/"}]'
kapply <<'Y'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: allow-probe, namespace: m01-triage}
spec:
  podSelector: {matchLabels: {app: portal}}
  policyTypes: [Ingress]
  ingress:
  - from:
    - podSelector: {matchLabels: {role: probe}}
    ports:
    - {protocol: TCP, port: 80}
Y
wait_deploy m01-triage portal 120s
for i in 1 2 3 4 5 6 7 8; do
  if k -n m01-triage exec probe -- wget -qO- -T 3 http://portal > "$COURSE_DIR/out.txt" 2>/dev/null; then break; fi
  sleep 3
done
cat > "$COURSE_DIR/causes.txt" <<'T'
Deployment env referenced ConfigMap key LEVELS but the key is LEVEL (CreateContainerConfigError)
Readiness probe path /ready returned 404 so Pods never became Ready and the Service had no endpoints
NetworkPolicy deny-all blocked ingress and no policy allowed the probe Pod
T
