# The dashboard's Linux terminal: a plain exam-like host (bash, k alias, vim without personal settings).
FROM docker:27-cli AS docker
FROM mikefarah/yq:4 AS yq
FROM kindest/node:v1.37.0 AS node

FROM debian:trixie-slim
ARG HELM_VERSION=v4.0.4
RUN apt-get update && apt-get install -y --no-install-recommends \
      bash-completion ca-certificates curl dnsutils jq less nano openssl procps sudo tmux tree vim wget \
    && rm -rf /var/lib/apt/lists/*
RUN set -e; a=$(dpkg --print-architecture); f=helm-$HELM_VERSION-linux-$a.tar.gz; cd /tmp; \
    curl -fsSLO https://get.helm.sh/$f; curl -fsSL https://get.helm.sh/$f.sha256sum | sha256sum -c -; \
    tar xzf $f; mv linux-$a/helm /usr/local/bin/helm; rm -rf /tmp/*
COPY --from=node /usr/bin/kubectl /usr/local/bin/kubectl
COPY --from=yq /usr/bin/yq /usr/local/bin/yq
COPY --from=docker /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker /usr/local/libexec/docker/cli-plugins/docker-buildx /usr/local/libexec/docker/cli-plugins/docker-buildx
RUN kubectl completion bash > /etc/bash_completion.d/kubectl && helm completion bash > /etc/bash_completion.d/helm
# system-wide vim defaults: syntax colours, but no mouse mode, so selecting text to copy works
RUN printf 'let g:skip_defaults_vim = 1\nsyntax on\nset mouse=\n' > /etc/vim/vimrc.local
ARG KP_UID=1000
RUN useradd -m -u $KP_UID -s /bin/bash candidate && echo 'candidate ALL=(ALL) NOPASSWD:ALL' > /etc/sudoers.d/candidate
COPY bashrc /home/candidate/.bashrc
COPY entry.sh /usr/local/bin/entry.sh
RUN chown candidate: /home/candidate/.bashrc && chmod 755 /usr/local/bin/entry.sh
ENV LANG=C.UTF-8
USER candidate
ENTRYPOINT ["entry.sh"]
