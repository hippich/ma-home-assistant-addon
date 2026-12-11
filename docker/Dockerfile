# syntax=docker/dockerfile:1

ARG UPSTREAM_VERSION
FROM ghcr.io/music-assistant/server:${UPSTREAM_VERSION} AS upstream

# Apply unified patch files from ./patches in an isolated Alpine stage so we
# don't need to install patch/apt packages into the final runtime image.
FROM alpine:3.21 AS patcher
RUN apk add --no-cache patch
COPY --from=upstream /app/venv/lib /tmp/venv-lib
COPY patches /tmp/patches
RUN set -eu; \
    SITE_DIR=$(echo /tmp/venv-lib/python*/site-packages); \
    test -d "$SITE_DIR/music_assistant"; \
    mkdir -p /out; \
    cp -a "$SITE_DIR/music_assistant" /out/music_assistant; \
    applied=0; \
    for p in /tmp/patches/*.patch; do \
      [ -e "$p" ] || continue; \
      echo "Applying patch: $p"; \
      patch -d /out -p1 --batch --forward --no-backup-if-mismatch < "$p"; \
      applied=$((applied + 1)); \
    done; \
    test "$applied" -gt 0; \
    echo "Applied $applied patch(es) successfully."

FROM upstream
ARG REPO_URL="https://github.com/hippich/ma-home-assistant-addon"
LABEL org.opencontainers.image.source="${REPO_URL}"

RUN --mount=type=bind,from=patcher,source=/out/music_assistant,target=/mnt/patched \
    set -eu; \
    SITE_DIR=$(echo /app/venv/lib/python*/site-packages); \
    rm -rf "$SITE_DIR/music_assistant"; \
    cp -a /mnt/patched "$SITE_DIR/music_assistant"; \
    chmod -R 777 "$SITE_DIR/music_assistant"; \
    /app/venv/bin/python -m compileall -f -q "$SITE_DIR/music_assistant"; \
    /app/venv/bin/python -c "import music_assistant.providers.ytmusic"
