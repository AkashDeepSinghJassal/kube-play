source "$KP_ROOT/engine/lib.sh"
# node labels are shared cluster state: remove only the label this question puts on nodes (never `disk`)
k label node --all m04-role- >/dev/null 2>&1 || true
