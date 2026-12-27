source "$KP_ROOT/engine/lib.sh"
course overlay/app.properties <<'Y'
tier=gold
Y
course overlay/kustomization.yaml <<'Y'
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: b04-kust
resources:
- ../base
configMapGenerator:
- name: web-cfg
  literals:
  - MODE=prod
  files:
  - app.properties
secretGenerator:
- name: web-sec
  literals:
  - token=abc123
images:
- name: nginx
  newTag: 1.27-alpine
patches:
- path: patch.yaml
Y
course overlay/patch.yaml <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 3
  template:
    spec:
      containers:
      - name: web
        ports:
        - containerPort: 80
          name: http
        env:
        - name: MODE
          valueFrom:
            configMapKeyRef:
              name: web-cfg
              key: MODE
        volumeMounts:
        - name: cfg
          mountPath: /etc/app
      volumes:
      - name: cfg
        configMap:
          name: web-cfg
Y
cd "$COURSE_DIR"
k apply -k overlay
k kustomize overlay > rendered.yaml
wait_deploy b04-kust web
