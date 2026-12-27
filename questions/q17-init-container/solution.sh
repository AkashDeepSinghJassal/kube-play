source "$KP_ROOT/engine/lib.sh"
k -n q17-theatre expose deploy scripts --port=80
cat > "$COURSE_DIR/programme.yaml" <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: programme
  namespace: q17-theatre
spec:
  replicas: 1
  selector:
    matchLabels:
      app: programme
  template:
    metadata:
      labels:
        app: programme
    spec:
      terminationGracePeriodSeconds: 1
      initContainers:
      - name: wait
        image: busybox:1.36
        command: ["sh", "-c", "until nslookup scripts.q17-theatre.svc.cluster.local; do echo waiting for scripts; sleep 2; done"]
      - name: stamp
        image: busybox:1.36
        command: ["sh", "-c", "echo \"doors open at 19:30\" > /pages/index.html"]
        volumeMounts:
        - name: pages
          mountPath: /pages
      containers:
      - name: programme
        image: nginx:1.27-alpine
        volumeMounts:
        - name: pages
          mountPath: /usr/share/nginx/html
      volumes:
      - name: pages
        emptyDir: {}
Y
k apply -f "$COURSE_DIR/programme.yaml"
wait_deploy q17-theatre programme
