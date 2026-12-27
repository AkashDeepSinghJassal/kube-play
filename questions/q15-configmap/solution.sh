source "$KP_ROOT/engine/lib.sh"
k -n q15-status patch cm status-files --type=merge -p '{"data":{"home.html":null,"index.html":"<h1>All systems are running</h1>\n"}}'
k -n q15-status create configmap status-settings --from-literal=REGION=eu
k -n q15-status patch deploy status-page --type=json -p '[{"op":"replace","path":"/spec/template/spec/containers/0/env","value":[{"name":"REGION","valueFrom":{"configMapKeyRef":{"name":"status-settings","key":"REGION"}}}]}]'
wait_deploy q15-status status-page
