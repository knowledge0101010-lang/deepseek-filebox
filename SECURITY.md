# Security

## Reporting

Report suspected vulnerabilities privately via GitHub Security Advisories
(repository **Security** tab → *Report a vulnerability*) instead of a public
issue. Do not attach a real filebox database or real credentials — a minimal
synthetic fixture (like `tests/test_smoke.py`) is enough.

## What the box contains — treat it as sensitive

- The SQLite box stores the **full contents** of indexed source files
  (up to `--max-mb`). Anyone with the `.db` file has those files.
  Store and share it accordingly; it is git-ignored (`*.db`) for a reason.
- Secret-bearing files are **indexed by name/size only, never stored**:
  `.env*`, `*.pem`, `*.key`, `*.p12`, `*.pfx`, `*.keystore`, `id_rsa` /
  `id_ed25519` / …, `.netrc`, `credentials(.json)`. This is a safety net,
  not a secret scanner — a token pasted into a `.py` file will be stored.
  See `docs/LIMITATIONS.md` (no secret/malware scanning).
- Boxes built by older versions may already contain `.env` contents.
  Rebuild the box (or purge those `contents` rows) if that matters.

## Trust boundaries

- **A box DB is untrusted input.** `extract`, `canonical`, and
  `diet_build` validate DB-supplied paths/hashes so rows cannot write
  outside the chosen output directory, but `cat` will happily print
  whatever content a crafted DB contains. Only open boxes you built.
- **Defaults point at the author's Windows paths.** Pass `--db` and
  `--sources` explicitly on any other machine so you index what you mean to.
- **Local operator** (`tools/operator_mcp.py`, `window_ctl.py`,
  `deepseek_chat.py`): real mouse/keyboard/window input is disabled unless
  `--enable-input` is passed; dry-run is the default otherwise, coordinates
  are bounds-checked, actions are rate-limited and audit-logged, and
  `operator_panic` locks input for the session. Never expose an
  `--enable-input` operator to an untrusted agent or network.
- Read-only tools open the DB with SQLite `mode=ro`; `filebox_build.py`
  is the only writer. Do not run two `fill` processes on one DB.
