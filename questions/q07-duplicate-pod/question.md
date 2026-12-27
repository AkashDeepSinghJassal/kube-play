---
id: q07
title: A delivery route is served twice
topics: pods, namespaces, labels, annotations, troubleshooting
difficulty: easy
weight: 4
minutes: 5
namespaces: q07-depot, q07-harbour
source: https://kubernetes.io/docs/concepts/overview/working-with-objects/namespaces/
---
## Task
Two teams run delivery Pods, in Namespace `q07-depot` and in Namespace `q07-harbour`. The environment variable `ROUTE` of each container says which route the Pod serves.

By mistake the route **baltic** is served twice, by one Pod in each of the two Namespaces.

- Keep the baltic Pod in the Namespace that has the label `region=north`.
- Delete the other baltic Pod.
- Add the annotation `checked-by=dispatch` to the baltic Pod that remains.
- Do not change or delete any other Pod.

## Hints
- `k get ns --show-labels` shows the labels of the Namespaces.
- `k -n <namespace> describe pod | grep -E '^Name:|ROUTE'` shows the route of every Pod in a Namespace.
- `k annotate pod <name> key=value` adds an annotation.

## Solution
```bash
k get ns -l region=north                                          # q07-harbour
k -n q07-depot describe pod | grep -E '^Name:|ROUTE'              # baltic: courier-3
k -n q07-harbour describe pod | grep -E '^Name:|ROUTE'            # baltic: courier-6
k -n q07-depot delete pod courier-3 --now
k -n q07-harbour annotate pod courier-6 checked-by=dispatch
```
