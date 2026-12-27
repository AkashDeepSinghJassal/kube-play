---
id: b18
title: Fix an app that gets 403 from the Kubernetes API
topics: rbac, serviceaccounts, troubleshooting
difficulty: medium
weight: 6
minutes: 7
namespaces: b18-catalog
source: https://kubernetes.io/docs/reference/access-authn-authz/rbac/
---
## Task
The Deployment `catalog` in Namespace `b18-catalog` asks the Kubernetes API for the list of Services every few seconds. Its logs show `HTTP 403`.

The ServiceAccount, Role and RoleBinding already exist, but they contain mistakes.

1. Find the mistakes and fix them, so that the logs of `catalog` show `HTTP 200`.
2. Keep the names of the Role (`service-lister`) and the RoleBinding (`catalog`). The app must be able to `get` and `list` Services in `b18-catalog`, and nothing more.

Do not change the Deployment or its ServiceAccount.

## Hints
- `k -n b18-catalog logs deploy/catalog --tail=5` shows what the app gets back.
- Which ServiceAccount does the Deployment use? Compare its name **and Namespace** with the subject in the RoleBinding.
- Resource names in a Role are plural, as in `k api-resources`.
- There is more than one mistake. `k auth can-i list services --as=system:serviceaccount:<namespace>:<name>` tells you when all are fixed.

## Solution
Two mistakes: the RoleBinding points to the ServiceAccount in the wrong Namespace, and the Role says `service` instead of `services`.
```bash
k -n b18-catalog get deploy catalog -o jsonpath='{.spec.template.spec.serviceAccountName}'
k -n b18-catalog describe role,rolebinding
k -n b18-catalog edit role service-lister       # resources: ["services"]
k -n b18-catalog edit rolebinding catalog       # subjects[0].namespace: b18-catalog
k -n b18-catalog auth can-i list services --as=system:serviceaccount:b18-catalog:catalog
k -n b18-catalog logs deploy/catalog --tail=3
```
