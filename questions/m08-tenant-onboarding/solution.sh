source "$KP_ROOT/engine/lib.sh"
k label ns m08-tenant tenant=acme --overwrite
k -n m08-tenant create quota tenant-cap --hard=pods=5,requests.cpu=1,limits.cpu=2
kapply <<'Y'
apiVersion: v1
kind: LimitRange
metadata: {name: tenant-defaults, namespace: m08-tenant}
spec:
  limits:
  - type: Container
    default: {cpu: 200m, memory: 128Mi}
    defaultRequest: {cpu: 100m, memory: 64Mi}
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: deny-all, namespace: m08-tenant}
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: {name: allow-dns, namespace: m08-tenant}
spec:
  podSelector: {}
  policyTypes: [Egress]
  egress:
  - to:
    - namespaceSelector: {matchLabels: {kubernetes.io/metadata.name: kube-system}}
      podSelector: {matchLabels: {k8s-app: kube-dns}}
    ports:
    - {protocol: UDP, port: 53}
    - {protocol: TCP, port: 53}
Y
k -n m08-tenant create sa deployer
k -n m08-tenant create rolebinding deployer-edit --clusterrole=edit --serviceaccount=m08-tenant:deployer
k create clusterrole m08-ns-viewer --verb=get,list --resource=namespaces
k create clusterrolebinding m08-ns-viewer --clusterrole=m08-ns-viewer --group=m08-acme
cat > "$COURSE_DIR/rbac.txt" <<Y
deployer-create-deployments-tenant=$(k auth can-i create deployments -n m08-tenant --as=system:serviceaccount:m08-tenant:deployer)
deployer-create-deployments-default=$(k auth can-i create deployments -n default --as=system:serviceaccount:m08-tenant:deployer || true)
acme-list-namespaces=$(k auth can-i list namespaces --as=jane --as-group=m08-acme)
jane-list-namespaces=$(k auth can-i list namespaces --as=jane || true)
Y
sleep 5
