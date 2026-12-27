source "$KP_ROOT/engine/lib.sh"
cd "$COURSE_DIR/manifests"
sed -i.bak 's#batch/v1beta1#batch/v1#' cronjob.yaml
sed -i.bak 's#autoscaling/v2beta2#autoscaling/v2#' hpa.yaml
sed -i.bak 's#policy/v1beta1#policy/v1#' pdb.yaml
rm -f *.bak
python3 - <<'PY'
p = "deploy.yaml"
s = open(p).read().replace("  replicas: 2\n", "  replicas: 2\n  selector:\n    matchLabels:\n      app: api\n")
open(p, "w").write(s)
PY
k apply -f deploy.yaml -f cronjob.yaml -f hpa.yaml -f pdb.yaml
cat > "$COURSE_DIR/apis.txt" <<'Y'
Deployment=apps/v1
CronJob=batch/v1
HorizontalPodAutoscaler=autoscaling/v2
PodDisruptionBudget=policy/v1
Y
wait_deploy a09-legacy api
