source "$KP_ROOT/engine/lib.sh"
course site/Dockerfile <<'Y'
FROM httpd:2.4-alpine
ARG VERSION=1.0
LABEL version=$VERSION
COPY public/ /usr/local/apache2/htdocs/
EXPOSE 80
Y
docker build --build-arg VERSION=2.0 -t localhost:5001/b02/site:2.0 "$COURSE_DIR/site"
docker push localhost:5001/b02/site:2.0
k -n b02-build create deploy site --image=localhost:5001/b02/site:2.0 --replicas=2
k -n b02-build expose deploy site --port=80
wait_deploy b02-build site 120s
k -n b02-build exec deploy/site -- wget -qO- http://site > "$COURSE_DIR/curl.txt"
