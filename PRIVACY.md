# Privacy

DERPYBase runs on your own computer. Nothing you load into it leaves your computer unless you ask for that.

What connects to the internet, and when:

- **Installing and adding parts**: the installer downloads `uv`, a private Python and the packages listed in `installer/packages.csv` from their usual public sources (astral.sh, python.org builds, PyPI), and DERPYBase's own files from GitHub.
- **Updates**: Derpy checks GitHub for a newer version of the branch it came from, at most every six hours. Turn it off with `"auto_update": false` in Derpy's `config.json`.
- **Linking computers**: only if you run `derpy connect`. Derpy then writes small row files into a folder you pick (for example one your Google Drive app syncs). Derpy itself talks to no cloud service; your sync app moves the folder.
- **AI helpers**: only the helpers you sign in to (for example Claude Code, Codex) talk to their makers' services, under their own terms. `derpy agents --wake off` pauses them.
- **Local AI**: Ollama, if you use it, runs on your computer.

Derpy Home and the desktop apps listen only on `127.0.0.1` with a per-run token. There is no telemetry, no analytics and no crash reporting.
