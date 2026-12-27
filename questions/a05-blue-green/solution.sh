source "$KP_ROOT/engine/lib.sh"
k -n a05-bluegreen scale deploy web-green --replicas=2
wait_deploy a05-bluegreen web-green
k -n a05-bluegreen patch svc web -p '{"spec":{"selector":{"app":"web","version":"green"}}}'
k -n a05-bluegreen scale deploy web-blue --replicas=0
k -n a05-bluegreen get deploy web-green -o jsonpath='{.spec.template.spec.containers[0].image}' > "$COURSE_DIR/live.txt"
sleep 3
