ARG ARCHIVE_SOURCE=download
FROM debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0 AS debian

FROM scratch AS download
ADD --checksum=sha256:4f8b6d9da2a46b781da03dfaff2f4cd97b3eadf09c374fe5f6d3fbece05f3171 \
    https://download.jetbrains.com/idea/ideaIC-2025.2.6.5.tar.gz /ideaIC-2025.2.6.5.tar.gz

# ARCHIVE_SOURCE may name a local BuildKit context containing only the verified tarball.
FROM ${ARCHIVE_SOURCE} AS archive
FROM debian AS install
COPY image/vendor.sha256 /vendor.sha256
WORKDIR /archive
RUN --mount=type=bind,from=archive,source=/,target=/archive \
    sha256sum -c /vendor.sha256 \
    && mkdir -p /opt/idea \
    && tar -xzf ideaIC-2025.2.6.5.tar.gz --strip-components=1 --no-same-owner -C /opt/idea \
    && grep -Fx 'IC-252.28539.166' /opt/idea/build.txt

FROM debian AS runtime
LABEL org.opencontainers.image.title="Baseline Java 25 IntelliJ formatter" \
      org.opencontainers.image.version="0.1.1-idea.2025.2.6.5" \
      org.opencontainers.image.vendor="Baseline" \
      org.opencontainers.image.description="Local candidate; complete JetBrains IntelliJ IDEA Community build IC-252.28539.166"
# Owner-approved container update policy (profiles/web.md): refresh inherited
# packages and install current official APT packages in this instruction only.
# hadolint ignore=DL3008
RUN apt-get -o APT::Update::Error-Mode=any update \
    && apt-get --with-new-pkgs upgrade -y \
    && apt-get install -y --no-install-recommends \
        ca-certificates fontconfig fonts-dejavu-core libext2fs-dev libfreetype6 \
        libxext6 libxi6 libxrender1 libxtst6 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=install /opt/idea/ /opt/idea/
COPY style/baseline-java.xml image/style.sha256 /usr/local/share/baseline/
WORKDIR /usr/local/share/baseline
RUN sha256sum -c style.sha256
COPY --chmod=0555 image/format /usr/local/bin/baseline-format
# The JVM otherwise resolves UID 65534's passwd home to /nonexistent.
ENV HOME=/tmp/baseline-home \
    JAVA_TOOL_OPTIONS=-Duser.home=/tmp/baseline-home
WORKDIR /work
USER 65534:65534
ENTRYPOINT ["/usr/local/bin/baseline-format"]
CMD ["check"]
