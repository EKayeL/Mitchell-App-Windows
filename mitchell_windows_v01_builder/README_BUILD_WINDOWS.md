# Mitchell Lab Analysis v0.1 — Windows standalone builder

This ZIP is a **source/build kit**, not a Windows EXE compiled on Linux.
It uses the same QBA, Venn, Manhattan and IOX analysis sources as the
successfully assembled macOS v0.1 builder (with only Windows logging/path
adaptations). COSINOR is deliberately excluded.

The builder must run **on Windows 10/11 x64**, or on a **GitHub Actions Windows
runner**. The finished release will run with bundled Python and R—end users do
not need to install either language or use a command line.

## Option 1 — Build through GitHub (works from a Mac browser)

1. Create a **private** GitHub repository for this Windows build. You may reuse
   the Mitchell Lab repository if appropriate, but do not overwrite the
   unrelated web application at its root.
2. Upload **all contents** of this extracted builder package to the repository
   root, including the `app` and `builder` folders and the hidden `.github`
   directory. If GitHub's web uploader hides `.github`, create
   `.github/workflows/build-windows-standalone.yml` manually using GitHub's
   **Add file → Create new file**, pasting the included workflow text.
3. On GitHub open **Actions → Mitchell Lab v0.1 Windows standalone → Run workflow**.
4. Monitor the build. When it succeeds, open the workflow run's **Artifacts**
   section, download `Mitchell_Lab_Analysis_v0.1_Windows_x64` and extract it.
5. Distribute either the `...Setup.exe` installer (if built) or the
   `...Standalone.zip` archive to colleagues.

GitHub Actions runners fetch Windows dependencies from conda-forge. Large
scientific environments may exceed build time, storage, or the repository's
available Actions quota; check the build log for the exact result. This is
not a guarantee of a successful hosted build.

## Option 2 — Build on a Windows x64 computer

1. Extract the entire builder ZIP to a local directory, preferably a short
   path such as `C:\MitchellLabBuild` to reduce Windows path-length issues.
2. Double-click **`Build Mitchell Lab v0.1 Windows.cmd`**.
3. The builder downloads micromamba, Windows Python/R runtimes and precompiled CRAN R packages once,
   runs Python and R parsing and runtime relocation tests, then builds the
   launcher using PyInstaller.
4. A completed build creates `Release_v0.1\` containing:

   - `Mitchell_Lab_Analysis_v0.1_Windows_x64_Standalone.zip`
   - Optionally `Mitchell_Lab_Analysis_v0.1_Windows_x64_Setup.exe` if Inno Setup
     6 is installed on the **build machine**
   - `BUILD_DETAILS.txt`, `ZIP_SHA256.txt`

The archive's `Mitchell Lab Analysis.exe` and its `app` and `runtime-win-64.zip`
companions together constitute the distributable program. It is NOT safe to
send just the EXE. On first launch the archive is unpacked into the user's
`%LOCALAPPDATA%` directory and relocated with conda-unpack.

A Windows installer can be built with [Inno Setup](https://jrsoftware.org/isinfo.php).
The included `.iss` script enables per-user installation without administrator
privileges. GitHub Actions attempts to install Inno Setup automatically.

## Package contents and compatibility

- Python 3.12, Tkinter, numpy, pandas, openpyxl, xlrd
- R plus readxl, dplyr, tidyr, gridExtra, lubridate, openxlsx, ggplot2,
  stringr, purrr, VennDiagram, tibble, ggrepel (Windows CRAN binaries installed at build time)
- Desktop GUI (Tkinter), QBA source R Markdown, Venn/Manhattan R helpers,
  IOX conversion core
- COSINOR disabled

**Security and validation:** The generated EXE is unsigned and will likely
trigger Windows Defender SmartScreen or institutional execution restrictions.
Do not bypass enterprise security policy. Apply an appropriate code signature
and conduct reference-dataset comparison on a real Windows PC before making a
scientifically validated lab release. Windows builds and Conda relocation
cannot be tested from this Linux packaging environment.

**Troubleshooting:** Builder output/log `MitchellWindowsBuild.log`; end-user
launcher logs `%LOCALAPPDATA%\MitchellLabAnalysis\0.1.0\Logs`.
