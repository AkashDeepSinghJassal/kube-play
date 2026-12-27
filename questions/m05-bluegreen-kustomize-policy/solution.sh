source "$KP_ROOT/engine/lib.sh"
course green/kustomization.yaml <<'Y'
apiVersion: kustomize.config.k8s.io/v1beta1
kind: Kustomization
namespace: m05-shop
nameSuffix: -green
resources:
- ../base
labels:
- pairs: {version: green}
  includeSelectors: true
  includeTemplates: true
images:
- name: nginx
  newTag: 1.27-alpine
Y
k apply -k "$COURSE_DIR/green"
wait_deploy m05-shop shop-green
k -n m05-shop patch svc shop -p '{"spec":{"selector":{"app":"shop","version":"green"}}}'
k -n m05-shop scale deploy shop-blue --replicas=0
kapply <<'Y'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: shop-ingress, namespace: m05-shop}
spec:
  podSelector: {}
  policyTypes: [Ingress]
  ingress:
  - from:
    - namespaceSelector: {matchLabels: {team: web}}
    ports:
    - {protocol: TCP, port: 80}
Y
sleep 5
