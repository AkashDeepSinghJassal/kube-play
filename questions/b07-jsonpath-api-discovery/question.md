---
id: b07
title: JSONPath output and API discovery
topics: kubectl-output, jsonpath, api-deprecations
domains: observability
difficulty: easy
weight: 4
minutes: 6
namespaces: b07-fleet
source: https://kubernetes.io/docs/reference/kubectl/jsonpath/
---
## Task
Namespace `b07-fleet` runs a few Deployments and a Pod named `stuck`. Using `kubectl` output options, write these files (all in `{{COURSE}}`). Plain names only, one entry per line, no header unless stated:

1. `pods-by-age.txt`: the names of all Pods in `b07-fleet`, **oldest first** (sort by `.metadata.creationTimestamp`).
2. `images.txt`: the **unique** container images used by all Pods in `b07-fleet`, **sorted alphabetically**, extracted with JSONPath. JSONPath cannot sort or remove duplicates, so pipe its output through `| tr ' ' '\n' | sort -u` (one image per line, sorted, no duplicates).
3. `cols.txt`: a table of all Pods in `b07-fleet` made with `-o custom-columns`, with columns `NAME` (Pod name), `IMAGE` (image of the first container, `.spec.containers[0].image`) and `NODE` (`.spec.nodeName`). Keep the header line that kubectl prints.
4. `pending.txt`: the names of the Pods in `b07-fleet` in phase `Pending`, selected with a field selector (not by eye).
5. `api.txt`: for each of the kinds `CronJob`, `Ingress` and `HorizontalPodAutoscaler`, one line `Kind=apiVersion` with the **preferred** apiVersion served by this cluster, for example `Deployment=apps/v1`. Find them with `kubectl api-resources`, `api-versions` or `explain`.

## Hints
- `-o jsonpath='{range .items[*]}{.metadata.name}{"\n"}{end}'` prints one item per line.
- `kubectl get pods --sort-by=.metadata.creationTimestamp`.
- `--field-selector=status.phase=Pending`.
- `kubectl api-resources` prints the APIVERSION and KIND columns; `kubectl explain cronjob` shows the GROUP and VERSION.
- Use `sort -u` for unique sorted output.

## Solution
```bash
N="-n b07-fleet"
kubectl $N get pods --sort-by=.metadata.creationTimestamp -o jsonpath='{range .items[*]}{.metadata.name}{"\n"}{end}' > {{COURSE}}/pods-by-age.txt
kubectl $N get pods -o jsonpath='{range .items[*]}{.spec.containers[*].image}{"\n"}{end}' | tr ' ' '\n' | sort -u > {{COURSE}}/images.txt
kubectl $N get pods -o custom-columns='NAME:.metadata.name,IMAGE:.spec.containers[0].image,NODE:.spec.nodeName' > {{COURSE}}/cols.txt
kubectl $N get pods --field-selector=status.phase=Pending -o jsonpath='{range .items[*]}{.metadata.name}{"\n"}{end}' > {{COURSE}}/pending.txt
kubectl api-resources | grep -E ' (CronJob|Ingress|HorizontalPodAutoscaler)$'
cat > {{COURSE}}/api.txt <<'Y'
CronJob=batch/v1
Ingress=networking.k8s.io/v1
HorizontalPodAutoscaler=autoscaling/v2
Y
```
