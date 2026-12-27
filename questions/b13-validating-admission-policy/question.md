---
id: b13
title: ValidatingAdmissionPolicy replica limit
topics: admission, security
difficulty: hard
weight: 9
minutes: 11
namespaces: b13-policy, b13-free
cleanup: validatingadmissionpolicy/b13-replica-limit, validatingadmissionpolicybinding/b13-replica-limit
source: https://kubernetes.io/docs/reference/access-authn-authz/validating-admission-policy/
---
## Task
Namespace `b13-policy` carries the label `b13=guarded` and holds Deployment `ok` (2 replicas). Namespace `b13-free` has no such label. Use the built-in **ValidatingAdmissionPolicy** feature (API `admissionregistration.k8s.io/v1`, CEL expressions) to limit Deployments to 5 replicas in guarded namespaces only.

1. Create a ValidatingAdmissionPolicy named `b13-replica-limit`:
   - it matches `deployments` in apiGroup `apps` (version `v1`) for the operations `CREATE` and `UPDATE`
   - one validation with expression `object.spec.replicas <= 5` and message `max 5 replicas`
2. Create a ValidatingAdmissionPolicyBinding named `b13-replica-limit` that binds the policy with `validationActions: [Deny]` and applies it **only** to namespaces labelled `b13=guarded` (use a `namespaceSelector`).
3. Save both manifests in one file `{{COURSE}}/vap.yaml` and apply it.
4. Change Deployment `ok` to **4** replicas (this must work). Then try to change it to **8** replicas (this must be rejected by your policy). Save the error message the API server printed for the rejected change to `{{COURSE}}/denied.txt`. Deployment `ok` must end with 4 replicas.

   Use `kubectl patch`, `kubectl edit` or `kubectl apply` for the change. `kubectl scale` talks to the `deployments/scale` subresource, which the policy rule does not match.

## Hints
- The policy goes in `spec.matchConstraints.resourceRules` (`apiGroups`, `apiVersions`, `operations`, `resources`) and `spec.validations`.
- The binding needs `policyName`, `validationActions` and `matchResources.namespaceSelector.matchLabels`.
- A new policy may take a few seconds to become active. Retry the change to 8 replicas if it is still accepted at first (then set it back to 4).
- `k explain validatingadmissionpolicy.spec` and `k explain validatingadmissionpolicybinding.spec`.

## Solution
```yaml
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicy
metadata:
  name: b13-replica-limit
spec:
  failurePolicy: Fail
  matchConstraints:
    resourceRules:
    - apiGroups: ["apps"]
      apiVersions: ["v1"]
      operations: ["CREATE", "UPDATE"]
      resources: ["deployments"]
  validations:
  - expression: "object.spec.replicas <= 5"
    message: "max 5 replicas"
---
apiVersion: admissionregistration.k8s.io/v1
kind: ValidatingAdmissionPolicyBinding
metadata:
  name: b13-replica-limit
spec:
  policyName: b13-replica-limit
  validationActions: ["Deny"]
  matchResources:
    namespaceSelector:
      matchLabels:
        b13: guarded
```
```bash
k apply -f {{COURSE}}/vap.yaml
k -n b13-policy patch deploy ok -p '{"spec":{"replicas":4}}'
k -n b13-policy patch deploy ok -p '{"spec":{"replicas":8}}' 2> {{COURSE}}/denied.txt
cat {{COURSE}}/denied.txt     # ... denied request: max 5 replicas
```
