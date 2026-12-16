# DERPYBase public sandbox for a Hugging Face Docker Space: Studio, the sandbox MCP endpoint, and a small model.
# One door (port 7860, gateway.py); llama-server is only reachable from inside the box. Settings are rows: space.csv.
FROM ghcr.io/ggml-org/llama.cpp:server
RUN apt-get update && apt-get install -y --no-install-recommends python3 && rm -rf /var/lib/apt/lists/*
RUN useradd -m -u 1000 user
WORKDIR /home/user/app
COPY --chown=user kernel/derpybase_mini.py kernel/
COPY --chown=user kernel/examples/ kernel/examples/
COPY --chown=user modules/sandbox-mcp/ modules/sandbox-mcp/
COPY --chown=user semantic-layer/ux/studio.html semantic-layer/ux/studio.html
USER user
ENV HOME=/home/user LLAMA_CACHE=/home/user/.cache/llama
EXPOSE 7860
ENTRYPOINT ["python3", "modules/sandbox-mcp/space/gateway.py"]
