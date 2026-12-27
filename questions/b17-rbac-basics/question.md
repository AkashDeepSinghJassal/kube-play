---
id: b17
title: ServiceAccount, Role and RoleBinding for an app
topics: rbac, serviceaccounts
difficulty: easy
weight: 5
minutes: 5
namespaces: b17-reports
source: https://kubernetes.io/docs/reference/access-authn-authz/rbac/
---
## Task
The Deployment `reporter` in Namespace `b17-reports` runs as the `default` ServiceAccount. It needs its own identity that can read Pods.

1. Create a ServiceAccount `report-reader` in `b17-reports`.
2. Create a Role `pod-reader` in `b17-reports` that allows exactly `get`, `list` and `watch` on `pods`.
3. Create a RoleBinding `report-reader` that gives this Role to the ServiceAccount.
4. Make the Deployment `reporter` run as `report-reader`, and wait until the rollout has finished.

## Hints
- `k create role -h` and `k create rolebinding -h` show ready-made examples.
- A ServiceAccount is passed to `k create rolebinding` as `--serviceaccount=<namespace>:<name>`.
- `k set serviceaccount` changes the ServiceAccount of a Deployment.
- Test it: `k -n b17-reports auth can-i list pods --as=system:serviceaccount:b17-reports:report-reader`.

## Solution
```bash
k -n b17-reports create sa report-reader
k -n b17-reports create role pod-reader --verb=get,list,watch --resource=pods
k -n b17-reports create rolebinding report-reader --role=pod-reader --serviceaccount=b17-reports:report-reader
k -n b17-reports set serviceaccount deploy reporter report-reader
k -n b17-reports rollout status deploy reporter
```
