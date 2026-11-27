# Mitchell Lab Analysis v0.1 — Windows build candidate

- Intended audience: colleagues running **Windows 10/11 x64**.
- Intended standalone outputs: portable `.exe`+runtime ZIP; optional setup `.exe`.
- Program source reused from Mac v0.1 builder (same analysis_core and R assets).
- Enabled: Convert Txt / IOX, QBA, Venn, Manhattan.
- Excluded: COSINOR.
- Python and R bundled via conda-forge Windows packages; no user runtime installs.
- Builds only on native Windows; GitHub Actions Windows runners can build remotely.
- **Not a compiled Windows binary:** this supplied archive is a builder.
- **Not yet Windows-validated:** successful native build and reference outputs
  must be tested before distribution.
