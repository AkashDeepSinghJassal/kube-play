---
id: q11
title: Build and ship the release notes image
topics: containers, images, pods
difficulty: medium
weight: 8
minutes: 9
namespaces: q11-press
source: https://kubernetes.io/docs/concepts/containers/images/
---
## Task
The press office publishes release notes from a small container. The files for the image are in `{{COURSE}}/image/`.

1. Change the `Dockerfile`: set the environment variable `CHANNEL` to `stable-42`, and make the container run as user `1001` instead of root.
2. Build the image as `localhost:5001/release-notes:2.0` and push it to the registry.
3. An office without network access needs the image as a file. Save it to `{{COURSE}}/release-notes.tar`.
4. Create a Pod `release-notes` in Namespace `q11-press` that runs the image, and save the Pod's logs to `{{COURSE}}/pod.log`.

## Hints
- `ENV` and `USER` are Dockerfile instructions. Put them before `CMD`.
- `docker build -t <name>:<tag> <folder>`, then `docker push <name>:<tag>`.
- `docker save -h` shows how to write an image to a file.
- The nodes can pull from `localhost:5001`.

## Solution
```dockerfile
FROM alpine:3.20
COPY notes.sh /notes.sh
ENV CHANNEL=stable-42
USER 1001
CMD ["sh", "/notes.sh"]
```
```bash
docker build -t localhost:5001/release-notes:2.0 {{COURSE}}/image
docker push localhost:5001/release-notes:2.0
docker save -o {{COURSE}}/release-notes.tar localhost:5001/release-notes:2.0
k -n q11-press run release-notes --image=localhost:5001/release-notes:2.0
k -n q11-press wait pod/release-notes --for=condition=Ready --timeout=60s
k -n q11-press logs release-notes > {{COURSE}}/pod.log
```
