# Security and trust boundaries

Redlab runs local research jobs. Use a trusted checkout, toolchain and cache. The CLI and test scripts run Rust, Python and, for live verification, Java. The normal Java workflow downloads the pinned official server if missing, checks its SHA-256 digest and builds an observation agent from the pinned Tickwright checkout. See [third-party software](THIRD_PARTY.md).

- Use inputs you trust. A world, schematic, SQLite checkpoint, compressed trace or candidate batch can consume substantial CPU, memory and disk. The parsers and research utilities have no hostile-input sandbox. Inspect third-party designs separately before importing them.
- Keep the installation and writable cache under your control. The cache contains executable classes. Use a fresh cache if its provenance is uncertain. The launcher uses tools on PATH.
- Never include accounts, player data, tokens, launcher files, worlds or proprietary game libraries in a report. Share compact project evidence archives after inspecting their contents. Raw server logs can include local paths.
- For potential security problems, use GitHub private vulnerability reporting when available. Keep sensitive details out of public issues.
