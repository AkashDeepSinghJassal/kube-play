---
id: q02
title: Add a barcode scanner and list them all
topics: pods, kubectl-output, labels
difficulty: easy
weight: 4
minutes: 4
namespaces: q02-parcel
source: https://kubernetes.io/docs/reference/kubectl/#custom-columns
---
## Task
The parcel service runs its barcode scanners as Pods in Namespace `q02-parcel`. There are already four of them, `scanner-1` to `scanner-4`, all with the label `app=scanner`.

1. A new hall opens. Create a fifth Pod `scanner-5` in the same Namespace with the image `nginx:1.27-alpine`, the labels `app=scanner` and `hall=east`, and the environment variable `MODE` with the value `fast`.
2. Write a `kubectl` command to `{{COURSE}}/overview.sh` that prints a table of the scanner Pods with exactly the columns `NAME`, `IMAGE` and `NODE`, in this order, with this header line. It must list all Pods with the label `app=scanner` and no other Pods of the Namespace. It must work no matter which Namespace is currently selected.
3. One of the scanners still runs an old image version, older than the one of `scanner-5`. Write only the name of that Pod to `{{COURSE}}/outdated.txt`.

## Hints
- `k run -h` shows the options for labels and environment variables.
- `-o custom-columns=HEADER:.path.to.field,...` builds your own table.
- The node of a Pod is in `.spec.nodeName`, the image in `.spec.containers[0].image`.
- Filter by label with `-l`. Aliases such as `k` do not work in scripts, so write `kubectl` and set the Namespace with `-n`.

## Solution
```bash
k -n q02-parcel run scanner-5 --image=nginx:1.27-alpine --labels=app=scanner,hall=east --env=MODE=fast
echo "kubectl -n q02-parcel get pods -l app=scanner -o custom-columns=NAME:.metadata.name,IMAGE:.spec.containers[0].image,NODE:.spec.nodeName" > {{COURSE}}/overview.sh
sh {{COURSE}}/overview.sh                   # the IMAGE column shows nginx:1.26-alpine for scanner-3
echo scanner-3 > {{COURSE}}/outdated.txt
```
