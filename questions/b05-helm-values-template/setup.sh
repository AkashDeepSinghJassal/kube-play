source "$KP_ROOT/engine/lib.sh"
mkns b05-helm
rm -f "$COURSE_DIR"/values-default.yaml "$COURSE_DIR"/rendered.yaml "$COURSE_DIR"/override.yaml "$COURSE_DIR"/user-values.txt
helm repo add kp http://localhost:8879 --force-update >/dev/null
helm repo update kp >/dev/null
