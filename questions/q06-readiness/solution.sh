source "$KP_ROOT/engine/lib.sh"
k -n q06-bakery patch deploy oven -p '{"spec":{"template":{"spec":{"containers":[{"name":"oven","readinessProbe":{"httpGet":{"path":"/warm","port":80},"initialDelaySeconds":3,"periodSeconds":4,"successThreshold":2}}]}}}}'
wait_deploy q06-bakery oven
k -n q06-bakery get endpointslices -l kubernetes.io/service-name=oven -o jsonpath='{range .items[*].endpoints[?(@.conditions.ready==true)]}{.addresses[0]}{"\n"}{end}' > "$COURSE_DIR/endpoints.txt"
