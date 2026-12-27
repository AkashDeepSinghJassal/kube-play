source "$KP_ROOT/engine/lib.sh"
k -n q16-stadium patch deploy turnstiles --type=strategic -p '{"spec":{"template":{"spec":{"containers":[{"name":"gate-log","command":["sh","-c","tail -n+1 -F /data/gates.log"],"volumeMounts":[{"name":"data","mountPath":"/data"}]}]}}}}'
wait_deploy q16-stadium turnstiles
echo 27 > "$COURSE_DIR/jammed.txt"
