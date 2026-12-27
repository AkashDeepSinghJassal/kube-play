source "$KP_ROOT/engine/lib.sh"
N=m07-release
# evidence of the stall: the ReplicaSet events say "exceeded quota"
{ k -n $N describe rs; k -n $N get events --sort-by=.lastTimestamp; } > "$COURSE_DIR/events.txt"
k -n $N patch deploy billing --type=strategic -p '{
 "metadata":{"annotations":{"kubernetes.io/change-cause":"fix cpu request, add probe and hardening"}},
 "spec":{"template":{"spec":{"containers":[{"name":"billing",
  "resources":{"requests":{"cpu":"100m"}},
  "readinessProbe":{"httpGet":{"path":"/","port":80},"periodSeconds":3},
  "securityContext":{"allowPrivilegeEscalation":false,"capabilities":{"drop":["ALL"],"add":["CHOWN","SETGID","SETUID","NET_BIND_SERVICE"]}}}]}}}}'
wait_deploy $N billing 150s
k -n $N rollout history deploy/billing > "$COURSE_DIR/history.txt"
