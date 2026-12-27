source "$KP_ROOT/engine/lib.sh"
mkns b02-build
docker rmi -f localhost:5001/b02/site:2.0 >/dev/null 2>&1 || true
rm -f "$COURSE_DIR/curl.txt"
course site/Dockerfile <<'Y'
FROM httpd:2.4-alpine
COPY html/ /usr/local/apache2/htdocs/
Y
course site/public/index.html <<'Y'
<html><body><h1>build-me</h1></body></html>
Y
