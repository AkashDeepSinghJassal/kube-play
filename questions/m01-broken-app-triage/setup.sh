source "$KP_ROOT/engine/lib.sh"
mkns m01-triage
rm -f "$COURSE_DIR/out.txt" "$COURSE_DIR/causes.txt"
kapply <<'Y'
apiVersion: v1
kind: ConfigMap
metadata: {name: portal-cfg, namespace: m01-triage}
data:
  LEVEL: "info"
  REGION: "eu"
---
apiVersion: apps/v1
kind: Deployment
metadata: {name: portal, namespace: m01-triage}
spec:
  replicas: 2
  selector:
    matchLabels: {app: portal}
  template:
    metadata:
      labels: {app: portal}
    spec:
      containers:
      - name: web
        image: nginx:1.27-alpine
        ports: [{containerPort: 80}]
        env:
        - name: LOG_LEVEL
          valueFrom:
            configMapKeyRef: {name: portal-cfg, key: LEVELS}
        readinessProbe:
          httpGet: {path: /ready, port: 80}
          periodSeconds: 3
---
apiVersion: v1
kind: Service
metadata: {name: portal, namespace: m01-triage}
spec:
  selector: {app: portal}
  ports:
  - {port: 80, targetPort: 80}
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: deny-all, namespace: m01-triage}
spec:
  podSelector: {}
  policyTypes: [Ingress]
---
apiVersion: v1
kind: Pod
metadata:
  name: probe
  namespace: m01-triage
  labels: {role: probe}
spec:
  containers:
  - name: probe
    image: busybox:1.36
    command: ["sleep", "3600"]
Y
wait_pod m01-triage probe 90s
