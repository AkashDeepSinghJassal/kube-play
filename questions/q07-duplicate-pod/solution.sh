source "$KP_ROOT/engine/lib.sh"
k -n q07-depot delete pod courier-3 --now
k -n q07-harbour annotate pod courier-6 checked-by=dispatch
