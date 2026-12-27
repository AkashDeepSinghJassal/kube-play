source "$KP_ROOT/engine/lib.sh"
mkns a17-crd
kapply <<'Y'
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: widgets.a17.example.com
spec:
  group: a17.example.com
  scope: Namespaced
  names: {kind: Widget, plural: widgets, singular: widget}
  versions:
  - name: v1
    served: true
    storage: true
    schema:
      openAPIV3Schema:
        type: object
        x-kubernetes-preserve-unknown-fields: true
Y
k wait --for=condition=Established crd/widgets.a17.example.com --timeout=60s
