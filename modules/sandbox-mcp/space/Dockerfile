# DERPYBase public sandbox for a Hugging Face Docker Space: Studio, the sandbox MCP endpoint, and a small model.
# One door (port 7860, gateway.py); llama-server is only reachable from inside the box. Settings are rows: space.csv.
FROM ghcr.io/ggml-org/llama.cpp:server
RUN apt-get update && apt-get install -y --no-install-recommends python3 && rm -rf /var/lib/apt/lists/*
# Spaces run as uid 1000. Ubuntu 24.04 images (this one) already have uid 1000 ("ubuntu"), so reuse it rather
# than add a second user with the same id, which fails the build.
RUN (id -u 1000 >/dev/null 2>&1 || useradd -m -u 1000 user) && mkdir -p /home/user/app /home/user/.cache && chown -R 1000:1000 /home/user
WORKDIR /home/user/app
COPY --chown=1000:1000 kernel/derpybase_mini.py kernel/
COPY --chown=1000:1000 kernel/examples/ kernel/examples/
COPY --chown=1000:1000 modules/sandbox-mcp/ modules/sandbox-mcp/
COPY --chown=1000:1000 semantic-layer/ux/studio.html semantic-layer/ux/pipeline.html semantic-layer/ux/explain.html semantic-layer/ux/architecture.html semantic-layer/ux/tall_table.html semantic-layer/ux/
USER 1000
ENV HOME=/home/user LLAMA_CACHE=/home/user/.cache/llama
# The model goes into the image (space.csv model, model_file, model_sha256), so the box never starts without it.
RUN python3 modules/sandbox-mcp/space/fetch_model.py
EXPOSE 7860
ENTRYPOINT ["python3", "modules/sandbox-mcp/space/gateway.py"]
