source "$KP_ROOT/engine/lib.sh"
mkns q17-theatre
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: scripts
  namespace: q17-theatre
spec:
  replicas: 1
  selector:
    matchLabels:
      app: scripts
  template:
    metadata:
      labels:
        app: scripts
    spec:
      containers:
      - name: scripts
        image: nginx:1.27-alpine
        ports:
        - containerPort: 80
---
apiVersion: v1
kind: Service
metadata:
  name: programme
  namespace: q17-theatre
spec:
  selector:
    app: programme
  ports:
  - port: 80
Y
course programme.yaml <<'Y'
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
wait_deploy q17-theatre scripts
