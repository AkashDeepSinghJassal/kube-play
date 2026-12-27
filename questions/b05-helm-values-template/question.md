---
id: b05
title: Helm values, template and install
topics: helm
domains: deployment
difficulty: medium
weight: 6
minutes: 8
namespaces: b05-helm
source: https://helm.sh/docs/helm/helm_template/
---
## Task
The Helm repository `kp` is configured on your machine. Namespace `b05-helm` exists. Work with chart `kp/webapp` version **1.1.0** only.

1. Save the chart's default values to `{{COURSE}}/values-default.yaml`.
2. Render the chart with `helm template` for a release named `preview` with `replicaCount=3` and `image.tag=1.27-alpine` set using `--set`. Save the rendered manifests to `{{COURSE}}/rendered.yaml`. Do not install anything for this step.
3. Write a values file `{{COURSE}}/override.yaml` that sets `replicaCount: 2` and `service.type: ClusterIP`.
4. Install release `blog` in Namespace `b05-helm` from chart `kp/webapp` version 1.1.0 using `-f {{COURSE}}/override.yaml`, plus `--set image.tag=1.26-alpine`.
5. Save the user-supplied values of release `blog` (`helm get values`) to `{{COURSE}}/user-values.txt`.

When you are done, the Deployment of release `blog` must have 2 ready replicas running `nginx:1.26-alpine`.

## Hints
- `helm show values <chart> --version <v>` prints the defaults.
- `helm template <release> <chart>` prints manifests without installing; `--set a.b=c` sets nested keys.
- `helm get values <release>` shows only the values you supplied, not the chart defaults.

## Solution
```bash
helm show values kp/webapp --version 1.1.0 > {{COURSE}}/values-default.yaml
helm template preview kp/webapp --version 1.1.0 --set replicaCount=3 --set image.tag=1.27-alpine > {{COURSE}}/rendered.yaml
cat > {{COURSE}}/override.yaml <<'Y'
replicaCount: 2
service:
  type: ClusterIP
Y
helm -n b05-helm install blog kp/webapp --version 1.1.0 -f {{COURSE}}/override.yaml --set image.tag=1.26-alpine --wait
helm -n b05-helm get values blog > {{COURSE}}/user-values.txt
```
