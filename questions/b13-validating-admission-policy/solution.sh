source "$KP_ROOT/engine/lib.sh"
course vap.yaml <<'Y'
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
Y
k apply -f "$COURSE_DIR/vap.yaml"
k -n b13-policy patch deploy ok -p '{"spec":{"replicas":4}}'
# wait for the policy to become active, then record the rejection
for i in $(seq 1 30); do
  if k -n b13-policy patch deploy ok --dry-run=server -p '{"spec":{"replicas":8}}' >/dev/null 2>&1; then sleep 2; else break; fi
done
k -n b13-policy patch deploy ok -p '{"spec":{"replicas":8}}' 2> "$COURSE_DIR/denied.txt" || true
cat "$COURSE_DIR/denied.txt"
