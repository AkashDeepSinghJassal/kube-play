source "$KP_ROOT/engine/lib.sh"
mkns m06-orders
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: db
  namespace: m06-orders
spec:
  replicas: 1
  selector:
    matchLabels:
      app: db
  template:
    metadata:
      labels:
        app: db
    spec:
      containers:
      - name: db
        image: nginx:1.27-alpine
        ports:
        - containerPort: 80
        readinessProbe:
          httpGet:
            path: /healthz
            port: 80
          periodSeconds: 3
---
apiVersion: v1
kind: Service
metadata:
  name: db
  namespace: m06-orders
spec:
  selector:
    app: dbs
  ports:
  - port: 80
    targetPort: 80
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: orders
  namespace: m06-orders
spec:
  replicas: 1
  selector:
    matchLabels:
      app: orders
  template:
    metadata:
      labels:
        app: orders
    spec:
      initContainers:
      - name: wait-db
        image: busybox:1.36
        command:
        - sh
        - -c
        - |
          until wget -q -T 2 -O /dev/null http://db; do echo "waiting for db"; sleep 3; done
          echo "db is up"
      containers:
      - name: web
        image: nginx:1.27-alpine
        ports:
        - containerPort: 80
Y
sleep 8
