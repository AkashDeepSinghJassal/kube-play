source "$KP_ROOT/engine/lib.sh"
cat > "$COURSE_DIR/found.txt" <<'Y'
widgets: namespaced
gadgets: cluster
Y
printf 'small\nmedium\nlarge\n' > "$COURSE_DIR/sizes.txt"
course w3.yaml <<'Y'
apiVersion: b11.example.com/v1
kind: Widget
metadata: {name: w3, namespace: b11-crd}
spec: {size: large}
Y
k apply -f "$COURSE_DIR/w3.yaml"
k -n b11-crd patch widget w1 --type=merge -p '{"spec":{"size":"small"}}'
k -n b11-crd delete widget w2
k -n b11-crd get widgets > "$COURSE_DIR/list.txt"
