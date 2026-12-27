source "$KP_ROOT/engine/lib.sh"
k -n a11-probes patch deploy slow --type=strategic -p '{"spec":{"template":{"spec":{"containers":[{"name":"web","startupProbe":{"exec":{"command":["test","-f","/tmp/started"]},"periodSeconds":5,"failureThreshold":12},"readinessProbe":{"httpGet":{"path":"/","port":80},"periodSeconds":5}}]}}}}'
echo 60 > "$COURSE_DIR/budget.txt"
k -n a11-probes rollout status deploy/slow --timeout=120s
