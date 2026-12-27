---
id: q01
title: List the Namespaces of one department
topics: namespaces, labels, kubectl-output
difficulty: easy
weight: 2
minutes: 3
namespaces: q01-cart, q01-fraud, q01-invoice, q01-maps, q01-tax
source: https://kubernetes.io/docs/concepts/overview/working-with-objects/labels/
---
## Task
The finance department wants to know which Namespaces in the cluster are theirs. The Namespaces of the departments have the labels `owner` and `tier`.

1. Write the **names** of all Namespaces that have both `owner=finance` and `tier=live` to `{{COURSE}}/finance-live`, one name per line and nothing else.
2. Save a table of **all** Namespaces to `{{COURSE}}/owners.txt`. Next to the usual columns, it must have an extra column that shows the value of the label `owner` (it is empty for the Namespaces of the system).

## Hints
- `-l` accepts several conditions, separated by a comma.
- `-o name` prints `namespace/<name>`. Try `-o custom-columns=NAME:.metadata.name --no-headers` instead.
- `k get -h | grep label-columns` shows the option that turns a label into a column.

## Solution
```bash
k get ns -l owner=finance,tier=live -o custom-columns=NAME:.metadata.name --no-headers > {{COURSE}}/finance-live
k get ns -L owner > {{COURSE}}/owners.txt
```
