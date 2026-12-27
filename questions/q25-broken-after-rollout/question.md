---
id: q25
title: One shop went offline after an update
topics: troubleshooting, services, deployments, rollouts
difficulty: medium
weight: 8
minutes: 9
namespaces: q25-town
source: https://kubernetes.io/docs/tasks/debug/debug-application/debug-service/
---
## Task
Three shops of a small town have their websites in Namespace `q25-town`: the Deployments `bakery`, `brewery` and `butcher`, each with a Service of the same name on port `80`.

All three were updated today. Since then, one website does not answer, although **all Pods are Running and Ready**.

1. Find the shop that is offline and fix it. The version that was released today must stay in use, so do not roll back.
2. Write the cause in one or two sentences to `{{COURSE}}/cause.txt`: name the shop, and say what does not match.

## Hints
- Request each Service from a temporary Pod, or look for a Service without endpoints.
- `k -n q25-town get svc,pod --show-labels -o wide` lets you compare selectors and labels.
- `k rollout history deploy <name> --revision=<n>` shows what the update changed in the Pod template.
- You can fix it in the Service. No Pod has to be restarted.

## Solution
The update changed the label `release` of the `brewery` Pods from `v1` to `v2`, but the Service `brewery` still selects `release: v1`. So the Service has no endpoints.
```bash
k -n q25-town get endpointslices                     # brewery has none
k -n q25-town get svc brewery -o jsonpath='{.spec.selector}'
k -n q25-town get pod --show-labels
k -n q25-town patch svc brewery -p '{"spec":{"selector":{"release":"v2"}}}'
echo "The update changed the Pod label release to v2, but the Service brewery still selected release=v1." > {{COURSE}}/cause.txt
```
