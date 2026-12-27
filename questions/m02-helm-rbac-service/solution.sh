source "$KP_ROOT/engine/lib.sh"
N="-n m02-inv"
helm repo update kp >/dev/null
helm --kube-context "$KCTX" $N install inventory kp/webapp --version 1.2.0 --set replicaCount=2 --wait --timeout 90s
k $N create serviceaccount inv-sa
k $N apply -f - <<'Y'
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: inv-reader
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list"]
- apiGroups: [""]
  resources: ["configmaps"]
  verbs: ["get"]
Y
k $N create rolebinding inv-reader --role=inv-reader --serviceaccount=m02-inv:inv-sa
k $N set serviceaccount deploy/inventory inv-sa
k $N rollout status deploy/inventory --timeout=120s
k $N apply -f - <<'Y'
apiVersion: v1
kind: Service
metadata:
  name: inventory-lb
spec:
  selector:
    app.kubernetes.io/instance: inventory
  ports:
  - port: 9000
    targetPort: 80
Y
for r in "list pods" "get configmaps" "get secrets" "delete pods"; do
  k $N auth can-i $r --as=system:serviceaccount:m02-inv:inv-sa || true
done > "$COURSE_DIR/can.txt"
