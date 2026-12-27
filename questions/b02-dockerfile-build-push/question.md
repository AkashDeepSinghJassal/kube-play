---
id: b02
title: Fix a Dockerfile, build and push the image, and deploy it
topics: containers, images, deployments
domains: design-build
difficulty: hard
weight: 9
minutes: 11
namespaces: b02-build
cleanup:
source: https://docs.docker.com/reference/dockerfile/
---
## Task
A build context lives in `{{COURSE}}/site/`: a `Dockerfile` (based on `httpd:2.4-alpine`) and the web content in `public/index.html`. The Dockerfile is broken: it copies from a directory that does not exist, and it lacks a build argument, a label and a port declaration.

1. Fix `{{COURSE}}/site/Dockerfile` so that it:
   - copies the contents of `public/` to `/usr/local/apache2/htdocs/`;
   - declares `ARG VERSION=1.0`;
   - sets the image label `version` to the value of that argument (`LABEL version=$VERSION`);
   - declares `EXPOSE 80`.
2. Build the image as `localhost:5001/b02/site:2.0`, passing the build argument `VERSION=2.0`, then push it to the local registry at `localhost:5001`.
3. In Namespace `b02-build`, create a Deployment `site` with `2` replicas running `localhost:5001/b02/site:2.0` (the cluster nodes can pull from `localhost:5001`).
4. Expose it with a ClusterIP Service `site` on port `80`.
5. Fetch the page `/` through the Service from inside the cluster and save the response body to `{{COURSE}}/curl.txt`.

## Hints
- `docker build --build-arg VERSION=2.0 -t localhost:5001/b02/site:2.0 {{COURSE}}/site`
- `ARG` must appear before the `LABEL` that uses it, and after `FROM` (an ARG before `FROM` is not visible in the build stage).
- Check the push with `curl -s localhost:5001/v2/b02/site/tags/list` and the label with `docker inspect --format '{{ index .Config.Labels "version" }}' localhost:5001/b02/site:2.0`.
- `k -n b02-build create deploy site --image=... --replicas=2` and `k -n b02-build expose deploy site --port=80`
- Any Pod in the cluster with `wget` can fetch the page, for example `k -n b02-build exec deploy/site -- wget -qO- http://site`.

## Solution
```bash
cat > {{COURSE}}/site/Dockerfile <<'D'
FROM httpd:2.4-alpine
ARG VERSION=1.0
LABEL version=$VERSION
COPY public/ /usr/local/apache2/htdocs/
EXPOSE 80
D
docker build --build-arg VERSION=2.0 -t localhost:5001/b02/site:2.0 {{COURSE}}/site
docker push localhost:5001/b02/site:2.0
k -n b02-build create deploy site --image=localhost:5001/b02/site:2.0 --replicas=2
k -n b02-build expose deploy site --port=80
k -n b02-build rollout status deploy/site
k -n b02-build exec deploy/site -- wget -qO- http://site > {{COURSE}}/curl.txt
```
