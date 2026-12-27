source "$KP_ROOT/engine/lib.sh"
k -n a14-psa describe rs | grep -m1 'violates PodSecurity' > "$COURSE_DIR/violations.txt"
kapply <<'Y'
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
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        seccompProfile:
          type: RuntimeDefault
      containers:
      - name: app
        image: busybox:1.36
        command: ["sleep", "1d"]
        securityContext:
          allowPrivilegeEscalation: false
          capabilities:
            drop: ["ALL"]
        volumeMounts:
        - name: logs
          mountPath: /host-logs
      volumes:
      - name: logs
        emptyDir: {}
Y
k -n a14-psa rollout status deploy/blocked --timeout=120s
