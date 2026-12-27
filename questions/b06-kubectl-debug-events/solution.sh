source "$KP_ROOT/engine/lib.sh"
N=b06-debug
k -n $N debug web -c dbg --image=busybox:1.36 --target=web -- wget -qO- localhost:80
for i in $(seq 1 20); do
  k -n $N logs web -c dbg 2>/dev/null | grep -q "Welcome to nginx" && break
  sleep 2
done
k -n $N logs web -c dbg > "$COURSE_DIR/dbg.txt"
k -n $N debug crashy --copy-to=crashy-dbg --container=crashy -- sleep 3600
k -n $N get events --field-selector involvedObject.name=badimg,type=Warning \
  -o jsonpath='{.items[?(@.reason=="Failed")].message}' > "$COURSE_DIR/event.txt"
k -n $N set image pod/badimg badimg=nginx:1.27-alpine
k -n $N wait pod/crashy-dbg pod/badimg --for=condition=Ready --timeout=90s
