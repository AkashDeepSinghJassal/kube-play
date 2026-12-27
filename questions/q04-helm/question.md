---
id: q04
title: Look after the library's Helm releases
topics: helm
difficulty: medium
weight: 8
minutes: 8
namespaces: q04-library
source: https://helm.sh/docs/intro/using_helm/
---
## Task
The city library runs its software as Helm releases in Namespace `q04-library`. The chart repository `kp` (http://localhost:8879) is already configured on your machine.

1. Write a Helm values file `{{COURSE}}/handbook-values.yaml` that sets **3 replicas** and the Service port **8080**. Then install a new release `handbook` from the chart `kp/webapp`, chart version **1.1.0**, with this file.
2. There are three older releases: `catalog`, `loans` and `returns`. One of them was installed with the value `image.tag=1.26-alpine`. Find it and change only this value to `1.27-alpine`. It must stay on the same chart version and keep all its other values.
3. Save the Kubernetes manifests that Helm rendered for the release `catalog` to `{{COURSE}}/catalog-manifest.yaml`.

Do not change the other two releases.

## Hints
- `helm show values kp/webapp --version 1.1.0` shows the names of the values. `helm install -h` shows how to pass a file.
- `helm -n q04-library get values <release>` shows the values a release was installed with. `helm -n q04-library ls` shows the chart versions.
- An upgrade takes the newest chart unless you give `--version`, and it can lose old values. Look for `reuse` in `helm upgrade -h`.
- `helm get -h` lists what you can read from a release, including its manifest.

## Solution
`{{COURSE}}/handbook-values.yaml`:
```yaml
replicaCount: 3
service:
  port: 8080
```
```bash
printf 'replicaCount: 3\nservice:\n  port: 8080\n' > {{COURSE}}/handbook-values.yaml
helm -n q04-library install handbook kp/webapp --version 1.1.0 -f {{COURSE}}/handbook-values.yaml

helm -n q04-library ls                       # shows the chart version of every release
helm -n q04-library get values catalog
helm -n q04-library get values loans
helm -n q04-library get values returns       # this one has image.tag 1.26-alpine
helm -n q04-library upgrade returns kp/webapp --version 1.0.0 --reuse-values --set image.tag=1.27-alpine

helm -n q04-library get manifest catalog > {{COURSE}}/catalog-manifest.yaml
```
