---
id: a17
title: Define a CustomResourceDefinition and a custom resource
topics: crds, yaml-authoring
difficulty: medium
weight: 6
minutes: 8
namespaces: a17-crd
cleanup: crd/backups.a17.example.com, crd/widgets.a17.example.com
source: inspired by https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/
---
## Task
The cluster already has an unrelated CRD `widgets.a17.example.com` (leave it alone). Create a new CustomResourceDefinition **`backups.a17.example.com`** and save its manifest as `{{COURSE}}/backup-crd.yaml`:

- group `a17.example.com`, kind `Backup`, plural `backups`, singular `backup`, short name `bk`, **Namespaced**
- one version `v1` (served and stored) with an OpenAPI schema where `spec` is an object with
  - `source` (string, **required**)
  - `retentionDays` (integer, **minimum 1**, **default 7**)
- additional printer columns `Source` (`.spec.source`) and `Retention` (`.spec.retentionDays`)

Then, using the new API:

1. Create a custom resource `nightly` in Namespace `a17-crd` with `spec.source: pvc/data` and **no** `retentionDays` (it must end up stored with 7).
2. Try to create a second one, `broken`, with `retentionDays: 0`. It must be rejected. Write the error message the API server printed to `{{COURSE}}/error.txt`. (`broken` must not exist afterwards.)
3. Write the names of all CRDs that belong to group `a17.example.com`, one per line, sorted, to `{{COURSE}}/crds.txt`.
4. Write the output of `kubectl explain` for the field `retentionDays` of your new kind to `{{COURSE}}/explain.txt`.

## Hints
- CRD names are `<plural>.<group>`. The schema lives under `spec.versions[].schema.openAPIV3Schema`.
- Structural schema: every level needs a `type`. `default` and `minimum` go on the property.
- Wait with `k wait --for=condition=Established crd/backups.a17.example.com`.
- `k get crd -o name | grep a17.example.com | sort`
- `k explain backup.spec.retentionDays`

## Solution
```yaml
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: backups.a17.example.com
spec:
  group: a17.example.com
  scope: Namespaced
  names: {kind: Backup, plural: backups, singular: backup, shortNames: [bk]}
  versions:
  - name: v1
    served: true
    storage: true
    additionalPrinterColumns:
    - {name: Source, type: string, jsonPath: .spec.source}
    - {name: Retention, type: integer, jsonPath: .spec.retentionDays}
    schema:
      openAPIV3Schema:
        type: object
        properties:
          spec:
            type: object
            required: [source]
            properties:
              source: {type: string}
              retentionDays: {type: integer, minimum: 1, default: 7}
```
```bash
k apply -f {{COURSE}}/backup-crd.yaml
k wait --for=condition=Established crd/backups.a17.example.com
cat <<Y | k apply -f -
apiVersion: a17.example.com/v1
kind: Backup
metadata: {name: nightly, namespace: a17-crd}
spec: {source: pvc/data}
Y
cat <<Y | k apply -f - 2> {{COURSE}}/error.txt
apiVersion: a17.example.com/v1
kind: Backup
metadata: {name: broken, namespace: a17-crd}
spec: {source: pvc/data, retentionDays: 0}
Y
k get crd -o name | grep a17.example.com | sed 's|.*/||' | sort > {{COURSE}}/crds.txt
k explain backup.spec.retentionDays > {{COURSE}}/explain.txt
```
