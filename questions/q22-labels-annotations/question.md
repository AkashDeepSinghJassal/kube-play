---
id: q22
title: Put the inspected vehicles back into service
topics: labels, annotations, pods
difficulty: easy
weight: 4
minutes: 5
namespaces: q22-fleet
source: https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/
---
## Task
In Namespace `q22-fleet`, every Pod stands for one vehicle. The label `vehicle` has the value `van`, `truck`, `bike` or `car`. All Pods have the label `status=waiting` and the annotation `note` with the text "book inspection".

This morning every vehicle except the bikes passed its inspection:

1. Change the label `status` to `ready` on all Pods that are **not** a `bike`.
2. **Remove** the annotation `note` from the Pods that now have `status=ready`.
3. Write the names of the Pods that are still waiting to the file `{{COURSE}}/waiting.txt`, one name per line.

The bikes must keep their label and their annotation.

## Hints
- A label selector can also say "not equal".
- `k label` refuses to change an existing label unless you add an option. Its error message names the option.
- `k annotate` removes an annotation when you write its name with a minus sign at the end.
- `-o name` prints one object per line, with `pod/` in front of each name. That form is accepted.

## Solution
```bash
k -n q22-fleet label pod -l 'vehicle!=bike' status=ready --overwrite
k -n q22-fleet annotate pod -l status=ready note-
k -n q22-fleet get pod -l status=waiting -o name > {{COURSE}}/waiting.txt
```
