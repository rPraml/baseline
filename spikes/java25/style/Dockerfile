FROM debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates fontconfig fonts-dejavu-core libext2fs-dev libfreetype6 \
       libxext6 libxi6 libxrender1 libxtst6 \
    && rm -rf /var/lib/apt/lists/*
ENV HOME=/state
WORKDIR /work
USER 65534:65534
ENTRYPOINT ["/idea/bin/format.sh"]
