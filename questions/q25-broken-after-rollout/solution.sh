source "$KP_ROOT/engine/lib.sh"
k -n q25-town patch svc brewery -p '{"spec":{"selector":{"release":"v2"}}}'
echo "The update changed the Pod label release to v2, but the Service brewery still selected release=v1." > "$COURSE_DIR/cause.txt"
