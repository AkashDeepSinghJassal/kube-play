source "$KP_ROOT/engine/lib.sh"
N="-n b07-fleet"
k $N get pods --sort-by=.metadata.creationTimestamp -o jsonpath='{range .items[*]}{.metadata.name}{"\n"}{end}' > "$COURSE_DIR/pods-by-age.txt"
k $N get pods -o jsonpath='{range .items[*]}{.spec.containers[*].image}{"\n"}{end}' | tr ' ' '\n' | sort -u > "$COURSE_DIR/images.txt"
k $N get pods -o custom-columns='NAME:.metadata.name,IMAGE:.spec.containers[0].image,NODE:.spec.nodeName' > "$COURSE_DIR/cols.txt"
k $N get pods --field-selector=status.phase=Pending -o jsonpath='{range .items[*]}{.metadata.name}{"\n"}{end}' > "$COURSE_DIR/pending.txt"
cat > "$COURSE_DIR/api.txt" <<'Y'
CronJob=batch/v1
Ingress=networking.k8s.io/v1
HorizontalPodAutoscaler=autoscaling/v2
Y
