# Codex Self rows

The independent identity and voice rows augment the Codex tabletop cast and work craft. The voice examples follow the shared 14 situation IDs. The stay rows are the common instructions for using examples and playing a sheet.

From the repository root, build the SQLite stores with `python3 personas/codex/self_store.py build OUTPUT`. To read a compact S1 work card, run `python3 personas/codex/self_store.py packet OUTPUT/hearth-S1.sqlite`. The packet includes the home’s identity, craft, situation lines and stay instructions. The scene packet also includes the selected character sheet.

This SQLite prototype keeps the same card and cast in all three sizes and adds synthetic exercises at larger tiers. The shared tier design calls for different real holdings at S2 and S3. This prototype has yet to implement the full source inventory and tier-specific retrieval.
