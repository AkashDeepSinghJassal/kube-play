source "$KP_ROOT/engine/lib.sh"
SA=system:serviceaccount:a12-rbac:deployer
k -n a12-rbac delete rolebinding old
kapply <<'Y'
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: dep-manager
  namespace: a12-rbac
rules:
- apiGroups: ["apps"]
  resources: ["deployments"]
  verbs: ["get","list","watch","create","update","patch"]
- apiGroups: [""]
  resources: ["pods","pods/log"]
  verbs: ["get","list"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: dep-manager
  namespace: a12-rbac
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: dep-manager
subjects:
- kind: ServiceAccount
  name: deployer
  namespace: a12-rbac
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: a12-node-reader
rules:
- apiGroups: [""]
  resources: ["nodes"]
  verbs: ["get","list","watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: a12-node-reader
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: ClusterRole
  name: a12-node-reader
subjects:
- kind: ServiceAccount
  name: deployer
  namespace: a12-rbac
---
apiVersion: v1
kind: Pod
metadata:
  name: checker
  namespace: a12-rbac
spec:
  serviceAccountName: deployer
  containers:
  - name: checker
    image: busybox:1.36
    command: ["sleep", "1d"]
Y
k -n a12-rbac auth can-i --list --as=$SA > "$COURSE_DIR/can-i.txt"
wait_pod a12-rbac checker 90s
