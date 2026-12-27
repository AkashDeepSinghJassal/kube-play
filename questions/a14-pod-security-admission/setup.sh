source "$KP_ROOT/engine/lib.sh"
mkns a14-psa
k label ns a14-psa pod-security.kubernetes.io/enforce=restricted pod-security.kubernetes.io/warn=restricted --overwrite >/dev/null
kapply <<'Y' 2>&1 | grep -v -i "warning" || true
apiVersion: apps/v1
kind: Deployment
metadata:
  name: blocked
  namespace: a14-psa
spec:
  replicas: 2
  selector:
    matchLabels:
      app: blocked
  template:
    metadata:
      labels:
        app: blocked
    spec:
      hostNetwork: true
      containers:
      - name: app
        image: busybox:1.36
        command: ["sleep", "1d"]
        securityContext:
          privileged: true
          capabilities:
            add: ["NET_ADMIN"]
        volumeMounts:
        - name: logs
          mountPath: /host-logs
      volumes:
      - name: logs
        hostPath:
          path: /var/log
Y
for i in $(seq 1 30); do
  [ -n "$(k -n a14-psa describe rs 2>/dev/null | grep 'violates PodSecurity')" ] && break; sleep 2
done
exit 0
