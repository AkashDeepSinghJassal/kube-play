source "$KP_ROOT/engine/lib.sh"
cat > "$COURSE_DIR/image/Dockerfile" <<'Y'
FROM alpine:3.20
COPY notes.sh /notes.sh
ENV CHANNEL=stable-42
USER 1001
CMD ["sh", "/notes.sh"]
Y
docker build -q -t localhost:5001/release-notes:2.0 "$COURSE_DIR/image"
docker push -q localhost:5001/release-notes:2.0
docker save -o "$COURSE_DIR/release-notes.tar" localhost:5001/release-notes:2.0
k -n q11-press run release-notes --image=localhost:5001/release-notes:2.0
wait_pod q11-press release-notes
sleep 1
k -n q11-press logs release-notes > "$COURSE_DIR/pod.log"
