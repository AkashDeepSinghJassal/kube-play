source "$KP_ROOT/engine/lib.sh"
k get ns -l owner=finance,tier=live -o custom-columns=NAME:.metadata.name --no-headers > "$COURSE_DIR/finance-live"
k get ns -L owner > "$COURSE_DIR/owners.txt"
