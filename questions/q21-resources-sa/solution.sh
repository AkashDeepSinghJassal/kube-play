source "$KP_ROOT/engine/lib.sh"
k -n q21-render set resources deploy pdf-render --requests=cpu=40m,memory=32Mi --limits=memory=64Mi
k -n q21-render set serviceaccount deploy pdf-render render-sa
wait_deploy q21-render pdf-render
