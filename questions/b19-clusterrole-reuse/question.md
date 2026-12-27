---
id: b19
title: One ClusterRole, different access per Namespace
topics: rbac, serviceaccounts, namespaces
difficulty: medium
weight: 6
minutes: 7
namespaces: b19-ci, b19-dev, b19-prod
cleanup: clusterrole/b19-deployer
source: https://kubernetes.io/docs/reference/access-authn-authz/rbac/
---
## Task
The ServiceAccount `pipeline` in Namespace `b19-ci` deploys applications to other Namespaces.

1. Create a ClusterRole `b19-deployer` that allows `get`, `list`, `create` and `patch` on `deployments`.
2. In Namespace `b19-dev`, create a RoleBinding `pipeline` that gives this ClusterRole to `pipeline`.
3. In Namespace `b19-prod`, `pipeline` may only look: create a RoleBinding `pipeline` that uses the built-in ClusterRole `view`.
4. Ask Kubernetes whether `pipeline` can create Deployments in `b19-prod`, and write the answer (`yes` or `no`) to `{{COURSE}}/prod-create`.

`pipeline` must not get access to any other Namespace.

## Hints
- A RoleBinding can refer to a ClusterRole. The permissions then only apply in the Namespace of the RoleBinding.
- `k create rolebinding` has a `--clusterrole` option.
- The ServiceAccount lives in a different Namespace than the RoleBinding: `--serviceaccount=b19-ci:pipeline`.
- `k auth can-i` with `--as` prints `yes` or `no`.

## Solution
```bash
k create clusterrole b19-deployer --verb=get,list,create,patch --resource=deployments
k -n b19-dev create rolebinding pipeline --clusterrole=b19-deployer --serviceaccount=b19-ci:pipeline
k -n b19-prod create rolebinding pipeline --clusterrole=view --serviceaccount=b19-ci:pipeline
k -n b19-prod auth can-i create deployments --as=system:serviceaccount:b19-ci:pipeline > {{COURSE}}/prod-create
```
A ClusterRoleBinding would be wrong here: it gives the permissions in every Namespace.
