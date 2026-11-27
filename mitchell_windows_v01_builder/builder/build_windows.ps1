# Build Mitchell Lab Analysis v0.1 Windows x64 standalone.
# Run on Windows 10/11 x64 or Windows GitHub Actions runner.
# End users will NOT need Python, R, Conda or the builder.
param([switch]$SkipInstaller)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest

$Project = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$Work = Join-Path $Project '.build_windows_v0.1'
$Release = Join-Path $Project 'Release_v0.1'
$Dist = Join-Path $Release 'Mitchell Lab Analysis'
$App = Join-Path $Project 'app'
$Builder = Join-Path $Project 'builder'
$RuntimeZip = Join-Path $Work 'runtime-win-64.zip'
$EnvDir = Join-Path $Work 'environment'
$Mamba = Join-Path $Work 'micromamba.exe'
$Log = Join-Path $Project 'MitchellWindowsBuild.log'
$TranscriptStarted = $false
New-Item -ItemType Directory -Force -Path $Work, $Release | Out-Null

function Run-Checked([string]$Exe, [string[]]$Arguments) {
    Write-Host "Running: $Exe $($Arguments -join ' ')"
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "Command failed (exit $LASTEXITCODE): $Exe $($Arguments -join ' ')"
    }
}

function Get-Rscript([string]$Prefix) {
    $candidates = @(
        'Scripts\Rscript.exe', 'Library\bin\Rscript.exe',
        'Library\lib\R\bin\Rscript.exe', 'Library\lib\R\bin\x64\Rscript.exe',
        'bin\Rscript.exe', 'Rscript.exe'
    )
    foreach ($rel in $candidates) {
        $found = Join-Path $Prefix $rel
        if (Test-Path -LiteralPath $found -PathType Leaf) { return $found }
    }
    $found = Get-ChildItem -LiteralPath $Prefix -Filter 'Rscript.exe' -File -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($found) { return $found.FullName }
    throw "No Rscript.exe found within $Prefix"
}

function Check-Modules([string]$Python, [string]$Rscript) {
    Run-Checked $Python @('-c', 'import sys,tkinter,pandas,numpy,openpyxl,xlrd; assert sys.version_info[:2]==(3,12); print("Python and Tk: OK")')
    Run-Checked $Rscript @('--vanilla', '-e', 'p<-c("readxl","dplyr","tidyr","gridExtra","lubridate","openxlsx","ggplot2","stringr","purrr","VennDiagram","tibble","ggrepel");stopifnot(all(vapply(p,requireNamespace,logical(1),quietly=TRUE)));cat("R package check: OK\n")')
}

try {
    Start-Transcript -Path $Log -Append | Out-Null
    $TranscriptStarted = $true
    Write-Host '=== Mitchell Lab Analysis v0.1 - Windows x64 standalone build ==='
    Write-Host "Build folder: $Project"
    if ($env:OS -ne 'Windows_NT') { throw 'Must build on Windows, not macOS or Linux.' }
    if (-not [Environment]::Is64BitOperatingSystem) { throw 'Windows 64-bit is required.' }

    foreach ($required in @('app\desktop_app.py','app\analysis_core.py','app\assets\analysis_runner.R','app\assets\QB_Breathing_Tag_Updated_Fin.Rmd','app\assets\venn_functions.R','app\assets\manhattan_functions.R','builder\windows_launcher.py')) {
        if (-not (Test-Path -LiteralPath (Join-Path $Project $required) -PathType Leaf)) { throw "Missing source file: $required" }
    }
    if (-not (Test-Path -LiteralPath $Mamba)) {
        Write-Host 'Downloading Windows x64 micromamba (BUILD MACHINE ONLY)...'
        $url = 'https://github.com/mamba-org/micromamba-releases/releases/latest/download/micromamba-win-64'
        Invoke-WebRequest -Uri $url -OutFile $Mamba -UseBasicParsing
    }
    Run-Checked $Mamba @('--version')
    $env:MAMBA_ROOT_PREFIX = Join-Path $Work 'mamba_cache'
    $env:CONDA_SUBDIR = 'win-64'
    $env:MAMBA_NO_BANNER = '1'
    if (-not (Test-Path -LiteralPath (Join-Path $EnvDir 'python.exe'))) {
        Write-Host 'Creating Windows Python + R environment (internet required on build machine)...'
        Run-Checked $Mamba @(
            'create','-y','-p',$EnvDir,'-c','conda-forge','--override-channels','--strict-channel-priority',
            'python=3.12','tk=8.6','numpy>=1.26,<3','pandas>=2.1,<3','openpyxl>=3.1,<4',
            'xlrd>=2,<3','pyinstaller>=6,<7','conda-pack>=0.9,<1',
            'r-base>=4.5,<4.6'
        )
    }
    $Python = Join-Path $EnvDir 'python.exe'
    if (-not (Test-Path -LiteralPath $Python)) { throw 'Python missing from newly created Windows environment.' }
    $Rscript = Get-Rscript $EnvDir
    $env:PATH = "$EnvDir;$EnvDir\Library\bin;$EnvDir\Scripts;$env:PATH"
    Write-Host 'Installing missing R packages as precompiled Windows CRAN binaries (build machine only)...'
    Run-Checked $Rscript @('--vanilla', (Join-Path $Builder 'install_r_packages_windows.R'))
    Check-Modules $Python $Rscript

    Write-Host 'Checking app Python code and analysis tests...'
    Run-Checked $Python @('-m','compileall','-q',$App)
    Run-Checked $Python @('-m','unittest','discover','-s',(Join-Path $App 'tests'),'-p','test_*.py','-v')
    Run-Checked $Rscript @('--vanilla','-e', "for(x in c('analysis_runner.R','venn_functions.R','manhattan_functions.R')) parse(file=file.path(commandArgs(TRUE)[1],x));cat('R scripts parse OK`n')", (Join-Path $App 'assets'))
    $QbaGenerated = Join-Path $Work 'qba_generated_test.R'
    Run-Checked $Python @((Join-Path $Builder 'generate_qba_smoke.py'), $App, $QbaGenerated)
    Run-Checked $Rscript @('--vanilla', '-e', 'parse(file=commandArgs(TRUE)[1]);cat("Generated QBA parses OK\n")', $QbaGenerated)

    if (-not (Test-Path -LiteralPath $RuntimeZip -PathType Leaf)) {
        Write-Host 'Packing complete Windows Python/R environment...'
        Run-Checked $Python @((Join-Path $Builder 'pack_and_check_runtime.py'), 'pack', $EnvDir, $RuntimeZip)
    } else {
        Write-Host 'Reusing previously packed Windows runtime ZIP.'
    }
    Run-Checked $Python @((Join-Path $Builder 'pack_and_check_runtime.py'), 'check', $RuntimeZip)

    Write-Host 'Relocating extracted runtime into a temporary test location...'
    $Smoke = Join-Path $Work 'relocation_smoke'
    if (Test-Path -LiteralPath $Smoke) { Remove-Item -LiteralPath $Smoke -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $Smoke | Out-Null
    Expand-Archive -LiteralPath $RuntimeZip -DestinationPath $Smoke -Force
    $SmokePython = Join-Path $Smoke 'python.exe'
    if (-not (Test-Path -LiteralPath $SmokePython)) { throw 'Packed Windows runtime is missing python.exe.' }
    $SmokeUnpack = Join-Path $Smoke 'Scripts\conda-unpack-script.py'
    if (-not (Test-Path -LiteralPath $SmokeUnpack)) { throw 'Packed Windows runtime lacks Scripts\conda-unpack-script.py.' }
    $env:PATH = "$Smoke;$Smoke\Library\bin;$Smoke\Scripts;$env:PATH"
    Run-Checked $SmokePython @($SmokeUnpack)
    Check-Modules $SmokePython (Get-Rscript $Smoke)
    Remove-Item -LiteralPath $Smoke -Recurse -Force
    $env:PATH = "$EnvDir;$EnvDir\Library\bin;$EnvDir\Scripts;$env:PATH"
    Write-Host 'Extracted Windows runtime passed relocation checks.'

    Write-Host 'Compiling Windows desktop launcher executable with PyInstaller...'
    $ExeBuild = Join-Path $Work 'exe_build'
    $SpecBuild = Join-Path $Work 'spec'
    $ExeDist = Join-Path $Work 'exe_dist'
    Run-Checked $Python @('-m','PyInstaller','--onefile','--windowed','--noconfirm','--clean',
        '--name','Mitchell Lab Analysis','--distpath',$ExeDist,'--workpath',$ExeBuild,
        '--specpath',$SpecBuild,(Join-Path $Builder 'windows_launcher.py'))
    $Exe = Join-Path $ExeDist 'Mitchell Lab Analysis.exe'
    if (-not (Test-Path -LiteralPath $Exe -PathType Leaf)) { throw 'PyInstaller did not produce the .exe launcher.' }

    if (Test-Path -LiteralPath $Dist) { Remove-Item -LiteralPath $Dist -Recurse -Force }
    New-Item -ItemType Directory -Force -Path $Dist | Out-Null
    Copy-Item -LiteralPath $Exe -Destination (Join-Path $Dist 'Mitchell Lab Analysis.exe')
    Copy-Item -LiteralPath $App -Destination (Join-Path $Dist 'app') -Recurse
    Copy-Item -LiteralPath $RuntimeZip -Destination (Join-Path $Dist 'runtime-win-64.zip')
    $digest = (Get-FileHash -LiteralPath $RuntimeZip -Algorithm SHA256).Hash.ToLowerInvariant()
    Set-Content -LiteralPath (Join-Path $Dist 'runtime.sha256') -Value "$digest  runtime-win-64.zip" -Encoding ascii
    Copy-Item -LiteralPath (Join-Path $Project 'FOR_COLLEAGUES_WINDOWS.md') -Destination (Join-Path $Dist 'READ_ME_FIRST.txt')
    # Eliminate Python cache source artifacts from distributable app folder.
    Get-ChildItem -LiteralPath (Join-Path $Dist 'app') -Filter '__pycache__' -Directory -Recurse | Remove-Item -Recurse -Force

    $Package = Join-Path $Release 'Mitchell_Lab_Analysis_v0.1_Windows_x64_Standalone.zip'
    if (Test-Path -LiteralPath $Package) { Remove-Item -LiteralPath $Package -Force }
    Write-Host 'Creating Windows standalone distribution ZIP...'
    Compress-Archive -LiteralPath $Dist -DestinationPath $Package -CompressionLevel Optimal
    $hash = (Get-FileHash -LiteralPath $Package -Algorithm SHA256).Hash
    Set-Content -LiteralPath (Join-Path $Release 'ZIP_SHA256.txt') -Value "$hash  $(Split-Path -Leaf $Package)" -Encoding ascii
    Run-Checked $Mamba @('list','-p',$EnvDir)
    @"
Mitchell Lab Analysis v0.1 - Windows x64
Built: $(Get-Date -Format s)
Windows 10/11 x64
Includes: Convert Txt, Quiet Breathing, Venn, Manhattan
COSINOR excluded
Runtime: Windows Python 3.12 + Conda-forge R, packaged offline
Archive SHA256: $digest
Signer: UN-SIGNED, NOT NOTARIZED; Windows SmartScreen warning possible
End-user executable: Mitchell Lab Analysis.exe (inside standalone ZIP)
Installer: Optional Inno Setup if available
"@ | Set-Content -LiteralPath (Join-Path $Release 'BUILD_DETAILS.txt') -Encoding utf8

    if (-not $SkipInstaller) {
        $iscc = @(
            "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
            "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
        ) | Where-Object { $_ -and (Test-Path -LiteralPath $_ -PathType Leaf) } | Select-Object -First 1
        if ($iscc) {
            Write-Host 'Compiling a double-click Windows setup installer with Inno Setup...'
            Run-Checked $iscc @((Join-Path $Builder 'MitchellLabAnalysis.iss'))
        } else {
            Write-Warning 'Inno Setup not found; a standalone ZIP was created successfully. Setup.exe is optional.'
        }
    }

    if (-not (Test-Path -LiteralPath $Package)) { throw 'Output archive missing despite successful build.' }
    Write-Host "`nBUILD COMPLETE - Windows x64 standalone"
    Write-Host "Portable ZIP: $Package"
    $setup = Join-Path $Release 'Mitchell_Lab_Analysis_v0.1_Windows_x64_Setup.exe'
    if (Test-Path -LiteralPath $setup) { Write-Host "Installer EXE: $setup" }
    Write-Host 'Colleagues do not need Python, R, conda or the builder.'
    Write-Host 'IMPORTANT: Test on a separate Windows PC before scientific distribution.'
}
catch {
    Write-Host "`nBUILD FAILED: $($_.Exception.Message)" -ForegroundColor Red
    Write-Host "Build log: $Log" -ForegroundColor Red
    exit 1
}
finally {
    if ($TranscriptStarted) { Stop-Transcript | Out-Null }
}
