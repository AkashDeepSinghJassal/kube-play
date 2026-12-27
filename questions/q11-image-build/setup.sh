source "$KP_ROOT/engine/lib.sh"
mkns q11-press
docker rmi localhost:5001/release-notes:2.0 >/dev/null 2>&1 || true
course image/Dockerfile <<'Y'
FROM alpine:3.20
COPY notes.sh /notes.sh
# TODO: channel and user
CMD ["sh", "/notes.sh"]
Y
course image/notes.sh <<'Y'
#!/bin/sh
while true; do
  echo "release notes for ${CHANNEL:-unknown channel}, published by user $(id -u)"
  sleep 5
done
Y
