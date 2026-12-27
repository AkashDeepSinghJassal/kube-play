source "$KP_ROOT/engine/lib.sh"
H() { helm --kube-context "$KCTX" -n q04-library "$@"; }
printf 'replicaCount: 3\nservice:\n  port: 8080\n' > "$COURSE_DIR/handbook-values.yaml"
H install handbook kp/webapp --version 1.1.0 -f "$COURSE_DIR/handbook-values.yaml"
H upgrade returns kp/webapp --version 1.0.0 --reuse-values --set image.tag=1.27-alpine
H get manifest catalog > "$COURSE_DIR/catalog-manifest.yaml"
wait_deploy q04-library handbook 90s
wait_deploy q04-library returns 90s
