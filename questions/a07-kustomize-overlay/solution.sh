source "$KP_ROOT/engine/lib.sh"
course overlays/prod/kustomization.yaml <<'Y'
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
resources:
- ../../base
namespace: a07-kust-prod
namePrefix: prod-
labels:
- pairs:
    env: prod
  includeSelectors: true
replicas:
- name: web
  count: 3
images:
- name: nginx
  newTag: 1.27-alpine
patches:
- path: resources.yaml
Y
course overlays/prod/resources.yaml <<'Y'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  template:
    spec:
      containers:
      - name: web
        resources:
          requests:
            cpu: 50m
            memory: 32Mi
Y
cd "$COURSE_DIR"
kubectl --context "$KCTX" kustomize overlays/prod > rendered.yaml
k apply -k overlays/prod
wait_deploy a07-kust-prod prod-web
