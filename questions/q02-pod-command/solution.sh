source "$KP_ROOT/engine/lib.sh"
k -n q02-parcel run scanner-5 --image=nginx:1.27-alpine --labels=app=scanner,hall=east --env=MODE=fast
wait_pod q02-parcel scanner-5
echo "kubectl --context $KCTX -n q02-parcel get pods -l app=scanner -o custom-columns=NAME:.metadata.name,IMAGE:.spec.containers[0].image,NODE:.spec.nodeName" > "$COURSE_DIR/overview.sh"
echo scanner-3 > "$COURSE_DIR/outdated.txt"
