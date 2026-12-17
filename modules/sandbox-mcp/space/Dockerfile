# DERPYBase public sandbox for a Hugging Face Docker Space: Studio, the sandbox MCP endpoint, and a small model.
# One door (port 7860, gateway.py); llama-server is only reachable from inside the box. Settings are rows: space.csv.
# Pinned: the floating :server tag moved on 2026-12-16 14:30Z to a build whose llama-server can't find its own
# libllama-server-impl.so (exit 127; /health showed it). b13360 is the build the Space ran fine on that morning.
# To move up: pick a newer server-bNNNNN tag, deploy, and check /health says "ready".
FROM ghcr.io/ggml-org/llama.cpp:server-b13360@sha256:7a29ee87450829dc927eca94657029b1a62c951acadc4587c91a786b6e7a2c5a
RUN apt-get update && apt-get install -y --no-install-recommends python3 && rm -rf /var/lib/apt/lists/*
# Spaces run as uid 1000. Ubuntu 24.04 images (this one) already have uid 1000 ("ubuntu"), so reuse it rather
# than add a second user with the same id, which fails the build.
RUN (id -u 1000 >/dev/null 2>&1 || useradd -m -u 1000 user) && mkdir -p /home/user/app /home/user/.cache && chown -R 1000:1000 /home/user
WORKDIR /home/user/app
COPY --chown=1000:1000 kernel/derpybase_mini.py kernel/
COPY --chown=1000:1000 kernel/examples/ kernel/examples/
COPY --chown=1000:1000 modules/sandbox-mcp/ modules/sandbox-mcp/
# The apps that are folders, from site/apps.csv (the preview site ships the same ones): /apps lists them
COPY --chown=1000:1000 site/apps.csv site/
COPY --chown=1000:1000 semantic-layer/ux/suite/ semantic-layer/ux/suite/
COPY --chown=1000:1000 semantic-layer/ux/journeys/ semantic-layer/ux/journeys/
COPY --chown=1000:1000 semantic-layer/ux/voice/ semantic-layer/ux/voice/
COPY --chown=1000:1000 semantic-layer/ux/feel/ semantic-layer/ux/feel/
COPY --chown=1000:1000 semantic-layer/ux/snap/ semantic-layer/ux/snap/
COPY --chown=1000:1000 semantic-layer/ux/studio.html semantic-layer/ux/pipeline.html semantic-layer/ux/explain.html semantic-layer/ux/architecture.html semantic-layer/ux/tall_table.html semantic-layer/ux/
USER 1000
# llama-server's own libraries (libllama-server-impl.so and friends) sit beside it in /app; the base image found them only
# because it ran from /app. /health showed exit 127 "cannot open shared object file" without this.
ENV HOME=/home/user LLAMA_CACHE=/home/user/.cache/llama LD_LIBRARY_PATH=/app
# The model goes into the image (space.csv model, model_file, model_sha256), so the box never starts without it.
RUN python3 modules/sandbox-mcp/space/fetch_model.py
EXPOSE 7860
ENTRYPOINT ["python3", "modules/sandbox-mcp/space/gateway.py"]
