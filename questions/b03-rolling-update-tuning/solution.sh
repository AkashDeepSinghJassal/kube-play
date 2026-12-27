source "$KP_ROOT/engine/lib.sh"
N="-n b03-rollout"
k $N patch deploy api --type merge -p '{"spec":{"minReadySeconds":5,"revisionHistoryLimit":3,"strategy":{"type":"RollingUpdate","rollingUpdate":{"maxSurge":1,"maxUnavailable":0}}}}'
k $N rollout pause deploy/api
k $N set image deploy/api api=nginx:1.27-alpine
k $N set resources deploy/api --requests=cpu=20m
k $N rollout resume deploy/api
k $N rollout status deploy/api --timeout=120s
k $N annotate deploy/api kubernetes.io/change-cause=tuned-rollout --overwrite
k $N rollout history deploy/api > "$COURSE_DIR/history.txt"
