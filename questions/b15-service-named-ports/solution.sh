source "$KP_ROOT/engine/lib.sh"
kapply <<'Y'
apiVersion: v1
kind: Service
metadata:
  name: shop
  namespace: b15-svc
spec:
  selector:
    app: shop
  sessionAffinity: ClientIP
  ports:
  - port: 8080
    targetPort: web
---
apiVersion: v1
kind: Service
metadata:
  name: shop-np
  namespace: b15-svc
spec:
  type: NodePort
  selector:
    app: shop
  ports:
  - port: 80
    targetPort: web
    nodePort: 30331
---
apiVersion: v1
kind: Service
metadata:
  name: shop-hl
  namespace: b15-svc
spec:
  clusterIP: None
  selector:
    app: shop
  ports:
  - port: 80
    targetPort: web
---
apiVersion: v1
kind: Service
metadata:
  name: legacy
  namespace: b15-svc
spec:
  type: ExternalName
  externalName: shop.b15-svc.svc.cluster.local
Y
sleep 3
k -n b15-svc get endpointslices -l kubernetes.io/service-name=shop -o jsonpath='{range .items[*].endpoints[*]}{.addresses[0]}{"\n"}{end}' | grep -c . > "$COURSE_DIR/eps.txt"
