---
id: q06
title: Send visitors only to a hot oven
topics: probes, pods
difficulty: easy
weight: 4
minutes: 4
namespaces: q06-bakery
source: https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/
---
## Task
A bakery runs its oven controller as the Deployment `oven` (image `nginx:1.27-alpine`, `2` replicas) with the Service `oven` in Namespace `q06-bakery`. Every Pod can serve the page `/warm` only about 8 seconds after it has started, but the Service sends visitors to it right away.

1. Add a **readiness probe** to the container of the existing Deployment. It is an HTTP GET of path `/warm` on port `80`. The first probe runs after `3` seconds, then one every `4` seconds, and the Pod is ready only after `2` successes in a row.
2. Wait until the rollout is finished.
3. Write the IP addresses of the Pods that now receive traffic from the Service `oven` to `{{COURSE}}/endpoints.txt`, one IP address per line and nothing else.

Do not add a liveness probe, and do not change anything else in the Deployment.

## Hints
- `k -n q06-bakery edit deploy oven` lets you add the probe to the container.
- The probe is a `readinessProbe` with `httpGet`. `k explain deploy.spec.template.spec.containers.readinessProbe` shows the names of the fields.
- The number of successes in a row is the field `successThreshold`.
- Changing the template creates new Pods with new addresses, so write the file after the rollout. `k -n q06-bakery get endpointslices` or `k -n q06-bakery get pod -o wide` shows them.

## Solution
```bash
k -n q06-bakery edit deploy oven        # add the probe below to the container, then save: this applies it
```
```yaml
        readinessProbe:
          httpGet:
            path: /warm
            port: 80
          initialDelaySeconds: 3
          periodSeconds: 4
          successThreshold: 2
```
```bash
k -n q06-bakery rollout status deploy oven
k -n q06-bakery get endpointslices -l kubernetes.io/service-name=oven    # column ENDPOINTS
k -n q06-bakery get endpointslices -l kubernetes.io/service-name=oven -o jsonpath='{range .items[*].endpoints[?(@.conditions.ready==true)]}{.addresses[0]}{"\n"}{end}' > {{COURSE}}/endpoints.txt
```
