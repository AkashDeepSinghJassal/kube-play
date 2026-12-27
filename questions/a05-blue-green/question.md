---
id: a05
title: Blue/green switch
topics: deployment-strategies, deployments, services
difficulty: medium
weight: 6
minutes: 7
namespaces: a05-bluegreen
source: https://kubernetes.io/docs/concepts/services-networking/service/
---
## Task
Namespace `a05-bluegreen` runs the "blue" version of the shop front end (Deployment `web-blue`, 2 replicas) behind Service `web`. The new "green" version (Deployment `web-green`) is staged with a single replica. Perform the blue/green cutover:

1. Scale `web-green` to **2** replicas and wait until they are ready.
2. Switch Service `web` so that it sends traffic **only** to the green Pods. Do not change the Service's name, port or type, and do not recreate it.
3. Scale `web-blue` down to **0** replicas. Keep the Deployment itself so that a rollback stays possible.
4. Write the image (with tag) of the Deployment that now serves live traffic into `{{COURSE}}/live.txt`.

## Hints
- `k -n a05-bluegreen get deploy,svc,ep -o wide --show-labels`
- Both Deployments share `app=web`; they differ in the `version` label.
- `k patch svc web -p '{"spec":{"selector":{...}}}'` merges the selector map; or `k edit svc web`.
- `jsonpath='{.spec.template.spec.containers[0].image}'`

## Solution
```bash
k -n a05-bluegreen scale deploy web-green --replicas=2
k -n a05-bluegreen rollout status deploy web-green
k -n a05-bluegreen patch svc web -p '{"spec":{"selector":{"app":"web","version":"green"}}}'
k -n a05-bluegreen scale deploy web-blue --replicas=0
k -n a05-bluegreen get deploy web-green -o jsonpath='{.spec.template.spec.containers[0].image}' > {{COURSE}}/live.txt
```
