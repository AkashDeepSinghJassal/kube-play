source "$KP_ROOT/engine/lib.sh"
echo 2 > "$COURSE_DIR/revision.txt"
k -n q08-cinema rollout undo deploy tickets --to-revision=2
wait_deploy q08-cinema tickets
k -n q08-cinema patch deploy tickets -p '{"spec":{"revisionHistoryLimit":3}}'
