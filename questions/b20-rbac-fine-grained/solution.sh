source "$KP_ROOT/engine/lib.sh"
k -n b20-vault delete rolebinding rotator
kapply <<'Y'
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: rotator
  namespace: b20-vault
rules:
- apiGroups: [""]
  resources: ["secrets"]
  resourceNames: ["db-cred"]
  verbs: ["get", "update"]
- apiGroups: ["apps"]
  resources: ["deployments/scale"]
  verbs: ["get", "patch"]
Y
k -n b20-vault create rolebinding rotator --role=rotator --serviceaccount=b20-vault:rotator
k -n b20-vault delete role everything
