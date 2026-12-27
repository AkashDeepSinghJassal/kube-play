source "$KP_ROOT/engine/lib.sh"
mkns m05-shop m05-clients m05-other
k label ns m05-clients team=web --overwrite >/dev/null
course base/deployment.yaml <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop
  labels:
    app: shop
spec:
  replicas: 2
  selector:
    matchLabels:
      app: shop
  template:
    metadata:
      labels:
        app: shop
    spec:
      containers:
      - name: nginx
        image: nginx:1.26-alpine
        ports:
        - containerPort: 80
        readinessProbe:
          httpGet: {path: /, port: 80}
          periodSeconds: 2
Y
course base/kustomization.yaml <<'Y'
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
- deployment.yaml
Y
# fingerprint of the pristine base, kept outside base/
(cd "$COURSE_DIR/base" && find . -type f | sort | xargs shasum -a 256) | shasum -a 256 > "$COURSE_DIR/.base.sha"
kapply <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: shop-blue
  namespace: m05-shop
  labels: {app: shop, version: blue}
spec:
  replicas: 2
  selector:
    matchLabels: {app: shop, version: blue}
  template:
    metadata:
      labels: {app: shop, version: blue}
    spec:
      containers:
      - name: nginx
        image: nginx:1.26-alpine
        ports: [{containerPort: 80}]
        readinessProbe: {httpGet: {path: /, port: 80}, periodSeconds: 2}
---
apiVersion: v1
kind: Service
metadata:
  name: shop
  namespace: m05-shop
spec:
  selector: {app: shop, version: blue}
  ports:
  - {port: 80, targetPort: 80}
---
apiVersion: v1
kind: Pod
metadata: {name: intruder, namespace: m05-shop}
spec:
  containers:
  - {name: c, image: "busybox:1.36", command: ["sleep", "3600"]}
---
apiVersion: v1
kind: Pod
metadata: {name: c, namespace: m05-clients}
spec:
  containers:
  - {name: c, image: "busybox:1.36", command: ["sleep", "3600"]}
---
apiVersion: v1
kind: Pod
metadata: {name: x, namespace: m05-other}
spec:
  containers:
  - {name: c, image: "busybox:1.36", command: ["sleep", "3600"]}
Y
wait_deploy m05-shop shop-blue
wait_pod m05-shop intruder 90s
wait_pod m05-clients c 90s
wait_pod m05-other x 90s
