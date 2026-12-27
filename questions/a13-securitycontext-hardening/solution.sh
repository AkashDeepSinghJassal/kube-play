source "$KP_ROOT/engine/lib.sh"
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: locked
  namespace: a13-lock
spec:
  replicas: 1
  selector:
    matchLabels:
      app: locked
  template:
    metadata:
      labels:
        app: locked
    spec:
      securityContext:
        runAsUser: 101
        runAsNonRoot: true
        fsGroup: 2000
        seccompProfile:
          type: RuntimeDefault
      containers:
      - name: web
        image: nginx:1.27-alpine
        ports:
        - containerPort: 8080
        securityContext:
          readOnlyRootFilesystem: true
          allowPrivilegeEscalation: false
          capabilities:
            drop: ["ALL"]
        volumeMounts:
        - name: conf
          mountPath: /etc/nginx/nginx.conf
          subPath: nginx.conf
        - name: tmp
          mountPath: /tmp
      volumes:
      - name: conf
        configMap:
          name: nginx-conf
      - name: tmp
        emptyDir: {}
Y
wait_deploy a13-lock locked 120s
