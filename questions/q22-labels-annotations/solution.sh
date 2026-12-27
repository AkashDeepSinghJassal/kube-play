source "$KP_ROOT/engine/lib.sh"
k -n q22-fleet label pod -l 'vehicle!=bike' status=ready --overwrite
k -n q22-fleet annotate pod -l status=ready note-
k -n q22-fleet get pod -l status=waiting -o name > "$COURSE_DIR/waiting.txt"
