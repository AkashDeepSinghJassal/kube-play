---
id: a09
title: Migrate removed API versions
topics: api-deprecations, yaml-authoring, troubleshooting
difficulty: medium
weight: 6
minutes: 8
namespaces: a09-legacy
source: https://kubernetes.io/docs/reference/using-api/deprecation-guide/
---
## Task
A team copied four manifests from an old cluster into `{{COURSE}}/manifests/` (`deploy.yaml`, `cronjob.yaml`, `hpa.yaml`, `pdb.yaml`). They all target Namespace `a09-legacy`, but applying them to this cluster fails. Some use API versions that were removed from Kubernetes, and one has a field that is mandatory in the current API.

1. Fix the manifest files **in place** (keep names, schedules, replica numbers and selectors as they are), so that all four objects can be applied. Use the **current stable** API version of each kind.
2. Apply them to the cluster and wait until Deployment `api` is ready.
3. Write the final `Kind=apiVersion` of the four objects to `{{COURSE}}/apis.txt`, one per line, for example `Deployment=apps/v1`.

## Hints
- `k apply -f` errors such as `no matches for kind ... in version ...` mean the API version is gone. `k api-versions` and `k api-resources` list what the server offers.
- `k explain cronjob --api-version=batch/v1` and `k explain hpa` show the current schema. Check `k api-resources | grep -i horizontal`.
- `apps/v1` Deployments require `spec.selector`; it must match the Pod template labels.
- The HPA stable version has been `autoscaling/v2` since 1.23.

## Solution
```bash
cd {{COURSE}}/manifests
sed -i 's#batch/v1beta1#batch/v1#' cronjob.yaml
sed -i 's#autoscaling/v2beta2#autoscaling/v2#' hpa.yaml
sed -i 's#policy/v1beta1#policy/v1#' pdb.yaml
# deploy.yaml: add under spec:
#   selector:
#     matchLabels:
#       app: api
k apply -f deploy.yaml -f cronjob.yaml -f hpa.yaml -f pdb.yaml
cat > ../apis.txt <<'Y'
Deployment=apps/v1
CronJob=batch/v1
HorizontalPodAutoscaler=autoscaling/v2
PodDisruptionBudget=policy/v1
Y
```
