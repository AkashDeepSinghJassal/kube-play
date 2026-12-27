source "$KP_ROOT/engine/lib.sh"
mkns b09-secrets
rm -f "$COURSE_DIR/pass.txt"
mkdir -p "$COURSE_DIR"
openssl req -x509 -newkey rsa:2048 -nodes -days 30 -subj "/CN=app.b09.example.test" \
  -keyout "$COURSE_DIR/tls.key" -out "$COURSE_DIR/tls.crt" >/dev/null 2>&1
