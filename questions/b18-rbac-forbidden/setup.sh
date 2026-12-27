source "$KP_ROOT/engine/lib.sh"
mkns b18-catalog
kapply <<'Y'
apiVersion: v1
kind: ServiceAccount
metadata:
  name: catalog
  namespace: b18-catalog
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: service-lister
  namespace: b18-catalog
rules:
- apiGroups: [""]
  resources: ["service"]
  verbs: ["get", "list"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: catalog
  namespace: b18-catalog
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: service-lister
subjects:
- kind: ServiceAccount
  name: catalog
  namespace: default
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: catalog
  namespace: b18-catalog
spec:
  replicas: 1
  selector:
    matchLabels: {app: catalog}
  template:
    metadata:
      labels: {app: catalog}
    spec:
      serviceAccountName: catalog
      terminationGracePeriodSeconds: 1
      containers:
      - name: catalog
        image: nginx:1.27-alpine
        command: ["sh", "-c"]
        args:
        - |
          d=/var/run/secrets/kubernetes.io/serviceaccount
          while true; do
            code=$(curl -s -o /dev/null -w '%{http_code}' --cacert $d/ca.crt -H "Authorization: Bearer $(cat $d/token)" \
              https://kubernetes.default.svc/api/v1/namespaces/$(cat $d/namespace)/services)
            echo "GET services: HTTP $code"
            sleep 3
          done
Y
wait_deploy b18-catalog catalog
