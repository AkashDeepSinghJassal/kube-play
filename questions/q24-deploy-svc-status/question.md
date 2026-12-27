---
id: q24
title: Launch the seat map
topics: deployments, services, serviceaccounts, kubectl-output
difficulty: medium
weight: 6
minutes: 7
namespaces: q24-airline
source: https://kubernetes.io/docs/concepts/workloads/controllers/deployment/
---
## Task
An airline launches a seat map for its booking page. The Deployment `seat-map` in Namespace `q24-airline` runs only one Pod so far, and it uses the `default` ServiceAccount.

1. Scale the Deployment to **3** replicas and make its Pods run as the existing ServiceAccount `seat-sa`.
2. Create a Service `seat-map` of type ClusterIP with **two named ports**: `web` on port `6060` and `admin` on port `6061`. Both lead to port `80` of the containers.
3. The operators want to know where the seat map runs. Write a `kubectl` command to `{{COURSE}}/nodes.sh` that prints **only the names of the Nodes** its Pods run on, one per line or separated by spaces. A name may appear more than once. The command must work from any current Namespace.

## Hints
- `k scale` and `k set serviceaccount` change an existing Deployment.
- A Service with several ports needs a `name` for each port. `k create service clusterip --dry-run=client -o yaml` or `k expose --dry-run=client -o yaml` give you a start.
- The Node of a Pod is in the field `.spec.nodeName`.
- Write `kubectl` in the script, not `k`, and set the Namespace.

## Solution
```bash
k -n q24-airline scale deploy seat-map --replicas=3
k -n q24-airline set serviceaccount deploy seat-map seat-sa
```
```yaml
apiVersion: v1
kind: Service
metadata:
  name: seat-map
  namespace: q24-airline
spec:
  selector:
    app: seat-map
  ports:
  - name: web
    port: 6060
    targetPort: 80
  - name: admin
    port: 6061
    targetPort: 80
```
```bash
k apply -f seat-svc.yaml       # the Service above
echo "kubectl -n q24-airline get pod -l app=seat-map -o jsonpath='{.items[*].spec.nodeName}'" > {{COURSE}}/nodes.sh
sh {{COURSE}}/nodes.sh
```
