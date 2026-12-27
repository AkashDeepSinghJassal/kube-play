---
id: a12
title: Least-privilege RBAC for a ServiceAccount
topics: rbac, serviceaccounts, security
difficulty: hard
weight: 8
minutes: 10
namespaces: a12-rbac
cleanup: clusterrole/a12-node-reader, clusterrolebinding/a12-node-reader
source: https://kubernetes.io/docs/reference/access-authn-authz/rbac/
---
## Task
Namespace `a12-rbac` has a ServiceAccount `deployer`. Someone gave it far too much power through a RoleBinding named `old`.

1. Delete the over-privileged RoleBinding `old` (do not touch the ServiceAccount).
2. Create a Role `dep-manager` in `a12-rbac` allowing:
   - on `deployments` (apps): `get`, `list`, `watch`, `create`, `update`, `patch`
   - on `pods` and `pods/log`: `get`, `list`
   Bind it to ServiceAccount `deployer` with a RoleBinding named `dep-manager`.
3. Create a ClusterRole `a12-node-reader` allowing `get`, `list`, `watch` on `nodes`, and bind it to `deployer` with a ClusterRoleBinding named `a12-node-reader`.
4. Create a Pod `checker` in `a12-rbac` (image `busybox:1.36`, command `sleep 1d`) that runs as ServiceAccount `deployer`.
5. Save the output of `kubectl auth can-i --list` for `deployer` in namespace `a12-rbac` (impersonate the ServiceAccount) to `{{COURSE}}/can-i.txt`.

`deployer` must not be able to delete Deployments, touch Secrets or create Pods, and it must get nothing in other namespaces.

## Hints
- `k -n a12-rbac get rolebinding,role` to see what exists. `k describe rolebinding old`.
- `k create role` takes only one resource group per `--resource`; for two rules use `--resource` twice or write YAML.
- ServiceAccount subject for `k create rolebinding`: `--serviceaccount=a12-rbac:deployer`.
- Impersonation: `--as=system:serviceaccount:a12-rbac:deployer`.

## Solution
```bash
k -n a12-rbac delete rolebinding old
k -n a12-rbac create role dep-manager --verb=get,list,watch,create,update,patch --resource=deployments.apps
k -n a12-rbac edit role dep-manager     # add the pods + pods/log rule: verbs get,list
k -n a12-rbac create rolebinding dep-manager --role=dep-manager --serviceaccount=a12-rbac:deployer
k create clusterrole a12-node-reader --verb=get,list,watch --resource=nodes
k create clusterrolebinding a12-node-reader --clusterrole=a12-node-reader --serviceaccount=a12-rbac:deployer
k -n a12-rbac run checker --image=busybox:1.36 --dry-run=client -o yaml --overrides='{"spec":{"serviceAccountName":"deployer"}}' -- sleep 1d | k apply -f -
k -n a12-rbac auth can-i --list --as=system:serviceaccount:a12-rbac:deployer > {{COURSE}}/can-i.txt
```
Role rules:
```yaml
rules:
- apiGroups: ["apps"]
  resources: ["deployments"]
  verbs: ["get","list","watch","create","update","patch"]
- apiGroups: [""]
  resources: ["pods","pods/log"]
  verbs: ["get","list"]
```
