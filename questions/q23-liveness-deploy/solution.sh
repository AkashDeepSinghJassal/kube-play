source "$KP_ROOT/engine/lib.sh"
k -n q23-entrance patch deploy badge-printer --type=strategic -p '{"spec":{"template":{"spec":{"containers":[{"name":"badge-printer","livenessProbe":{"httpGet":{"path":"/","port":80},"initialDelaySeconds":5,"periodSeconds":20,"failureThreshold":4}}]}}}}'
wait_deploy q23-entrance badge-printer
