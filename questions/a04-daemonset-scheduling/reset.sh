source "$KP_ROOT/engine/lib.sh"
# node labels are shared cluster state: remove the label this question puts on nodes
k label node --all disk- >/dev/null 2>&1 || true
