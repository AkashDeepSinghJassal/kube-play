source "$KP_ROOT/engine/lib.sh"
k -n q24-airline scale deploy seat-map --replicas=3
k -n q24-airline set serviceaccount deploy seat-map seat-sa
kapply <<'Y'
apiVersion: v1
kind: Service
metadata:
  name: seat-map
  namespace: q24-airline
spec:
  selector:
    app: seat-map
  ports:
  - name: web
    port: 6060
    targetPort: 80
  - name: admin
    port: 6061
    targetPort: 80
Y
echo "kubectl --context $KCTX -n q24-airline get pod -l app=seat-map -o jsonpath='{.items[*].spec.nodeName}'" > "$COURSE_DIR/nodes.sh"
wait_deploy q24-airline seat-map
