source "$KP_ROOT/engine/lib.sh"
k -n q19-radio expose deploy archive --port=8100 --target-port=80
kapply <<'Y'
apiVersion: v1
kind: Service
metadata:
  name: live
  namespace: q19-radio
spec:
  type: NodePort
  selector: {app: live}
  ports:
  - port: 8000
    targetPort: http
    nodePort: 30180
Y
echo archive.q19-radio:8100 > "$COURSE_DIR/address.txt"
