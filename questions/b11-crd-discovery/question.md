---
id: b11
title: Discover and use existing CRDs
topics: crds, operators
difficulty: medium
weight: 6
minutes: 8
namespaces: b11-crd
cleanup: crd/widgets.b11.example.com, crd/gadgets.b11.example.com
source: https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/
---
## Task
Someone installed two CustomResourceDefinitions in group `b11.example.com`. Do not modify or delete the CRDs. Namespace `b11-crd` already holds Widgets `w1` and `w2`, and the cluster has one Gadget named `b11-g1`.

1. Find out (with `kubectl api-resources` or `kubectl get crd`) whether the plural resources `widgets` and `gadgets` of this group are namespaced or cluster-scoped. Write exactly these two lines to `{{COURSE}}/found.txt`, using `namespaced` or `cluster` as the word after the colon:
   ```
   widgets: <namespaced|cluster>
   gadgets: <namespaced|cluster>
   ```
2. The field `spec.size` of a Widget only accepts a fixed set of values. Write those allowed values, one per line, to `{{COURSE}}/sizes.txt`. Use `kubectl explain` or the CRD itself to find them.
3. Create a Widget `w3` in Namespace `b11-crd` with `spec.size: large`. Save its manifest as `{{COURSE}}/w3.yaml` and apply it.
4. Change the size of Widget `w1` to `small`.
5. Delete Widget `w2`.
6. Write the output of listing all Widgets in Namespace `b11-crd` to `{{COURSE}}/list.txt`. It must contain the CRD's printer column `Size`.

## Hints
- `k api-resources --api-group=b11.example.com` has a `NAMESPACED` column.
- `k explain widget.spec.size` (or `k explain widgets.spec.size`) lists the enum.
- Short names work for custom resources too: `k get wd -n b11-crd`.
- `k patch widget w1 --type=merge -p '{"spec":{"size":"small"}}'`.

## Solution
```bash
k api-resources --api-group=b11.example.com
cat > {{COURSE}}/found.txt <<'Y'
widgets: namespaced
gadgets: cluster
Y
k explain widget.spec.size            # enum: small, medium, large
printf 'small\nmedium\nlarge\n' > {{COURSE}}/sizes.txt
cat > {{COURSE}}/w3.yaml <<'Y'
apiVersion: b11.example.com/v1
kind: Widget
metadata: {name: w3, namespace: b11-crd}
spec: {size: large}
Y
k apply -f {{COURSE}}/w3.yaml
k -n b11-crd patch widget w1 --type=merge -p '{"spec":{"size":"small"}}'
k -n b11-crd delete widget w2
k -n b11-crd get widgets > {{COURSE}}/list.txt
```
