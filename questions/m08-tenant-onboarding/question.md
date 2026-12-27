---
id: m08
title: Onboard a tenant namespace
topics: namespaces, rbac, quotas, limitranges, networkpolicy, serviceaccounts
domains: config-security, networking
difficulty: hard
mixed: true
weight: 10
minutes: 13
namespaces: m08-tenant
cleanup: clusterrole/m08-ns-viewer, clusterrolebinding/m08-ns-viewer
source: https://kubernetes.io/docs/concepts/policy/resource-quotas/
---
## Task
Namespace `m08-tenant` has just been created for tenant "acme". It contains one test Pod `probe` (`busybox:1.36`). Set the namespace up:

1. **Label** the namespace `tenant=acme`.
2. **ResourceQuota** `tenant-cap` in the namespace: at most `5` pods, `requests.cpu` `1`, `limits.cpu` `2`.
3. **LimitRange** `tenant-defaults` in the namespace, for containers: default limits `cpu: 200m`, `memory: 128Mi`; default requests `cpu: 100m`, `memory: 64Mi`. A Pod created without resources must receive these values.
4. **Network isolation** in the namespace:
   - NetworkPolicy `deny-all`: selects all Pods and denies all ingress **and** all egress.
   - NetworkPolicy `allow-dns`: selects all Pods and allows egress on UDP and TCP port `53` to the CoreDNS Pods only (Pods labelled `k8s-app=kube-dns` in namespace `kube-system`; use a single peer that combines a namespaceSelector on `kubernetes.io/metadata.name=kube-system` with the podSelector).

   Afterwards `probe` must still resolve DNS names but must not reach any Pod.
5. **ServiceAccount** `deployer` in the namespace, plus RoleBinding `deployer-edit` (in the namespace) that gives it the built-in ClusterRole `edit`. It must have no rights in other namespaces.
6. **ClusterRole** `m08-ns-viewer` allowing `get` and `list` on `namespaces`, and ClusterRoleBinding `m08-ns-viewer` binding it to the **group** `m08-acme`.
7. Answer these four questions with `kubectl auth can-i` (using impersonation) and write the four answers (`yes` or `no`) to `{{COURSE}}/rbac.txt` in exactly this format:
   ```
   deployer-create-deployments-tenant=<yes|no>   # ServiceAccount deployer, create deployments in m08-tenant
   deployer-create-deployments-default=<yes|no>  # ServiceAccount deployer, create deployments in namespace default
   acme-list-namespaces=<yes|no>                 # user jane in group m08-acme, list namespaces
   jane-list-namespaces=<yes|no>                 # user jane without any group, list namespaces
   ```
   (Write only the `name=answer` part, no comments.)

## Hints
- `k create quota`, `k create sa`, `k create rolebinding --clusterrole=edit --serviceaccount=ns:name`, `k create clusterrole`, `k create clusterrolebinding --group=...` give you most of the YAML.
- LimitRange needs `type: Container`, `default` (limits) and `defaultRequest` (requests).
- A single `to` entry with both `namespaceSelector` and `podSelector` means AND. Two entries mean OR.
- `k auth can-i create deployments -n m08-tenant --as=system:serviceaccount:m08-tenant:deployer`
- `k auth can-i list namespaces --as=jane --as-group=m08-acme`
- Test defaults with `k -n m08-tenant run t --image=busybox:1.36 --dry-run=server -o yaml -- sleep 5`.

## Solution
```bash
k label ns m08-tenant tenant=acme
k -n m08-tenant create quota tenant-cap --hard=pods=5,requests.cpu=1,limits.cpu=2
cat <<'Y' | k apply -f -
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
cat > {{COURSE}}/rbac.txt <<Y
deployer-create-deployments-tenant=$(k auth can-i create deployments -n m08-tenant --as=system:serviceaccount:m08-tenant:deployer)
deployer-create-deployments-default=$(k auth can-i create deployments -n default --as=system:serviceaccount:m08-tenant:deployer)
acme-list-namespaces=$(k auth can-i list namespaces --as=jane --as-group=m08-acme)
jane-list-namespaces=$(k auth can-i list namespaces --as=jane)
Y
```
