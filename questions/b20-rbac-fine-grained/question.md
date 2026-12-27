---
id: b20
title: Limit a Role to one Secret and to scaling
topics: rbac, serviceaccounts, secrets, security
difficulty: hard
weight: 8
minutes: 9
namespaces: b20-vault
source: https://kubernetes.io/docs/reference/access-authn-authz/rbac/
---
## Task
The ServiceAccount `rotator` in Namespace `b20-vault` changes a database password and then restarts the app by scaling it. Right now the RoleBinding `rotator` gives it the Role `everything`, which is far too much.

1. Create a Role `rotator` in `b20-vault` that allows only:
   - `get` and `update` on the Secret `db-cred`, and on no other Secret
   - `get` and `patch` on the `scale` subresource of `deployments`, but not on the Deployments themselves
2. Change the RoleBinding `rotator` so that it uses the Role `rotator` instead of `everything`. Its name and its ServiceAccount stay the same.
3. Delete the Role `everything`.

## Hints
- `k explain role.rules` shows the field that limits a rule to named objects.
- `k create role` accepts `--resource-name`, but it applies to every resource in the command. Use `--dry-run=client -o yaml` and add the second rule by hand.
- A subresource is written as `<resource>/<subresource>`. Deployments are in the API group `apps`.
- The `roleRef` of a RoleBinding cannot be changed. You have to delete the RoleBinding and create it again.

## Solution
```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: rotator
  namespace: b20-vault
rules:
- apiGroups: [""]
  resources: ["secrets"]
  resourceNames: ["db-cred"]
  verbs: ["get", "update"]
- apiGroups: ["apps"]
  resources: ["deployments/scale"]
  verbs: ["get", "patch"]
```
```bash
k -n b20-vault delete rolebinding rotator
k -n b20-vault create rolebinding rotator --role=rotator --serviceaccount=b20-vault:rotator
k -n b20-vault delete role everything
k -n b20-vault auth can-i get secret/db-cred --as=system:serviceaccount:b20-vault:rotator                    # yes
k -n b20-vault auth can-i get secret/api-key --as=system:serviceaccount:b20-vault:rotator                    # no
k -n b20-vault auth can-i patch deployments --subresource=scale --as=system:serviceaccount:b20-vault:rotator  # yes
```
