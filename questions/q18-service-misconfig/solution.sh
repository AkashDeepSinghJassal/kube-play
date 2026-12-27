source "$KP_ROOT/engine/lib.sh"
k -n q18-parking patch svc barrier --type=json -p '[{"op":"replace","path":"/spec/selector/app","value":"barrier"},{"op":"replace","path":"/spec/ports/0/targetPort","value":"web"}]'
