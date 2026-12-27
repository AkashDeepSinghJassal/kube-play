source "$KP_ROOT/engine/lib.sh"
mkns a07-kust-prod
course base/deployment.yaml <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
  labels:
    app: web
spec:
  replicas: 1
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      containers:
      - name: web
        image: nginx:1.26-alpine
        ports:
        - containerPort: 80
Y
course base/service.yaml <<'Y'
apiVersion: v1
kind: Service
metadata:
  name: web
  labels:
    app: web
spec:
  selector:
    app: web
  ports:
  - port: 80
    targetPort: 80
Y
course base/kustomization.yaml <<'Y'
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
- deployment.yaml
- service.yaml
Y
# fingerprint of the pristine base, kept outside base/ so it does not count as a change
(cd "$COURSE_DIR/base" && find . -type f | sort | xargs shasum -a 256) | shasum -a 256 > "$COURSE_DIR/.base.sha"
