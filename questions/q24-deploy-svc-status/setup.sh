source "$KP_ROOT/engine/lib.sh"
mkns q24-airline
k -n q24-airline create sa seat-sa
k -n q24-airline create deploy seat-map --image=httpd:2.4-alpine --replicas=1
wait_deploy q24-airline seat-map
