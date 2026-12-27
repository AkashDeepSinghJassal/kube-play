source "$KP_ROOT/engine/lib.sh"
mkns b11-crd
kapply <<'Y'
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: widgets.b11.example.com
spec:
  group: b11.example.com
  scope: Namespaced
  names: {kind: Widget, plural: widgets, singular: widget, shortNames: [wd]}
  versions:
  - name: v1
    served: true
    storage: true
    additionalPrinterColumns:
    - {name: Size, type: string, jsonPath: .spec.size}
    schema:
      openAPIV3Schema:
        type: object
        properties:
          spec:
            type: object
            properties:
              size:
                type: string
                description: Size class of the widget.
                enum: [small, medium, large]
---
apiVersion: apiextensions.k8s.io/v1
kind: CustomResourceDefinition
metadata:
  name: gadgets.b11.example.com
spec:
  group: b11.example.com
  scope: Cluster
  names: {kind: Gadget, plural: gadgets, singular: gadget}
  versions:
  - name: v1
    served: true
    storage: true
    schema:
      openAPIV3Schema:
        type: object
        properties:
          spec:
            type: object
            properties:
              power: {type: string}
Y
own crd/widgets.b11.example.com
own crd/gadgets.b11.example.com
k wait --for=condition=Established crd/widgets.b11.example.com crd/gadgets.b11.example.com --timeout=60s
for i in $(seq 1 15); do
  if kapply <<'Y'
apiVersion: b11.example.com/v1
kind: Widget
metadata: {name: w1, namespace: b11-crd}
spec: {size: medium}
---
apiVersion: b11.example.com/v1
kind: Widget
metadata: {name: w2, namespace: b11-crd}
spec: {size: large}
---
apiVersion: b11.example.com/v1
kind: Gadget
metadata: {name: b11-g1}
spec: {power: 5w}
Y
  then break; fi
  sleep 2
done
