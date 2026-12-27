---
id: q21
title: Convert documents within a memory budget
topics: resources, quotas, serviceaccounts, deployments
difficulty: medium
weight: 6
minutes: 7
namespaces: q21-render
source: https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/
---
## Task
An insurance company turns letters into PDF files. The Deployment `pdf-render` in Namespace `q21-render` should run **4** replicas, but not a single Pod starts. The Namespace has a ResourceQuota, which only accepts Pods with certain resource settings. Do not change the quota.

Fix the Deployment so that all 4 replicas are ready:

- each container requests `40m` CPU and `32Mi` memory
- the containers need no CPU limit, unless the quota asks for one
- each container gets the **largest** memory limit with which all 4 replicas still fit into the quota (look up the quota and calculate it)
- the Pods run as the existing ServiceAccount `render-sa`

## Hints
- `k -n q21-render describe quota` shows what is limited, and `k -n q21-render describe rs` shows why Pods are rejected.
- Divide the quota's total for `limits.memory` by the number of replicas.
- `k set resources` and `k set serviceaccount` change an existing Deployment.

## Solution
The quota allows `limits.memory=256Mi` in total, so each of the 4 Pods can have 64Mi.
```bash
k -n q21-render describe quota
k -n q21-render set resources deploy pdf-render --requests=cpu=40m,memory=32Mi --limits=memory=64Mi
k -n q21-render set serviceaccount deploy pdf-render render-sa
k -n q21-render rollout status deploy pdf-render
```
The container and Pod settings then look like this:
```yaml
      serviceAccountName: render-sa
      containers:
      - name: renderer
        image: nginx:1.27-alpine
        resources:
          requests:
            cpu: 40m
            memory: 32Mi
          limits:
            memory: 64Mi
```
