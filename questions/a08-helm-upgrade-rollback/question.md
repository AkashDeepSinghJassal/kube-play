---
id: a08
title: Helm upgrade, then roll back
topics: helm, rollouts, deployments
difficulty: hard
weight: 6
minutes: 8
namespaces: a08-helm
source: inspired by https://helm.sh/docs/helm/helm_upgrade/ and helm_rollback
---
## Task
Helm release `shop` (chart `kp/webapp` version 1.0.0) is installed in Namespace `a08-helm`. It was installed with `replicaCount=2` and `image.tag=1.26-alpine`. The chart repository `kp` is configured on your machine.

1. Write a values file `{{COURSE}}/prod-values.yaml` that sets `service.type` to `NodePort`.
2. Upgrade release `shop` to chart version **1.2.0** using that values file. The release must **keep** its earlier custom values (`replicaCount=2`, `image.tag=1.26-alpine`).
3. The upgrade turns out to be unwanted. Roll the release back to **revision 1**.
4. Save the output of `helm history` for release `shop` (taken after the rollback) to `{{COURSE}}/history.txt`.
5. Write the chart version (only the version number, for example `1.0.0`) that revision **2** of the release used to `{{COURSE}}/rev2-chart.txt`.

When you are done the release must be deployed with 2 healthy replicas.

## Hints
- `helm upgrade ... --version <v> -f <file>` alone **resets** values you set earlier with `--set`; look at `--reuse-values`.
- `helm history shop -n a08-helm` shows the chart version per revision; `helm get values shop --revision 2` shows what a revision used.
- A rollback creates a **new** revision (3) that copies revision 1.
- Helm 4 `helm ls` shows all statuses; Helm 3 hides failed/pending ones without `-a`.

## Solution
```bash
cat > {{COURSE}}/prod-values.yaml <<'Y'
service:
  type: NodePort
Y
helm -n a08-helm upgrade shop kp/webapp --version 1.2.0 -f {{COURSE}}/prod-values.yaml --reuse-values
helm -n a08-helm history shop
helm -n a08-helm rollback shop 1
helm -n a08-helm history shop > {{COURSE}}/history.txt
echo 1.2.0 > {{COURSE}}/rev2-chart.txt
```
