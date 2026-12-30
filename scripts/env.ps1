# Strict zero-C-drive environment guard for Systems-Lang-Study
$StudyRoot = "G:\ANTIGRAVITY\Systems-Lang-Study"
$CacheRoot = Join-Path $StudyRoot ".cache"
$ToolsRoot = Join-Path $StudyRoot ".tools"

foreach ($d in @(
    $CacheRoot,
    (Join-Path $CacheRoot "tmp"),
    (Join-Path $CacheRoot "cargo-target"),
    (Join-Path $CacheRoot "blood-home"),
    (Join-Path $CacheRoot "hf"),
    (Join-Path $CacheRoot "pip"),
    (Join-Path $CacheRoot "uv"),
    (Join-Path $CacheRoot "tectonic"),
    (Join-Path $CacheRoot "matplotlib")
)) {
    if (-not (Test-Path $d)) { New-Item -ItemType Directory -Force -Path $d | Out-Null }
}

$env:TEMP = Join-Path $CacheRoot "tmp"
$env:TMP = $env:TEMP
$env:CARGO_TARGET_DIR = Join-Path $CacheRoot "cargo-target"
$env:BLOOD_HOME = Join-Path $CacheRoot "blood-home"
$env:BLOOD_DB = Join-Path $CacheRoot "blood-db"
$env:HF_HOME = Join-Path $CacheRoot "hf"
$env:HF_HUB_CACHE = Join-Path $CacheRoot "hf\hub"
$env:UV_CACHE_DIR = Join-Path $CacheRoot "uv"
$env:PIP_CACHE_DIR = Join-Path $CacheRoot "pip"
$env:TECTONIC_CACHE_DIR = Join-Path $CacheRoot "tectonic"
$env:MPLCONFIGDIR = Join-Path $CacheRoot "matplotlib"

# Import Visual Studio x64 Native Tools environment (INCLUDE / LIB / Windows SDK) once per shell
$VsDevCmd = "K:\SOFTWARE_VISUAL_STUDIO\Product\VC\Auxiliary\Build\vcvars64.bat"
if (-not $env:VSCMD_VER -and (Test-Path $VsDevCmd)) {
    $dump = cmd /c "`"$VsDevCmd`" >nul 2>&1 && set"
    foreach ($line in $dump) {
        if ($line -match '^([^=]+)=(.*)$') {
            $k = $matches[1]; $v = $matches[2]
            if ($k -in @('INCLUDE','LIB','LIBPATH','WindowsSdkDir','WindowsSDKVersion','VCToolsInstallDir','VSCMD_VER','UniversalCRTSdkDir')) {
                Set-Item -Path ("Env:" + $k) -Value $v
            }
        }
    }
}

# Tool paths (all on G: or existing installed JDK/Rust/VS on K:)
$LlvmBin = Join-Path $ToolsRoot "llvm\bin"
$BloodBin = Join-Path $ToolsRoot "blood\bin"
$SharedTools = "G:\ANTIGRAVITY\Research Paper\.tools"
$TectonicDir = Join-Path $SharedTools "tectonic"
$LlamaDir = Join-Path $SharedTools "llama.cpp"

if (Test-Path (Join-Path $LlvmBin "clang.exe")) {
    $env:BLOOD_CC = Join-Path $LlvmBin "clang.exe"
}
$StdStore = Join-Path $ToolsRoot "blood\share\blood\std-store"
if (Test-Path $StdStore) {
    $env:BLOOD_STD_STORE = $StdStore
}

$extraPaths = @($BloodBin, $LlvmBin, $TectonicDir, $LlamaDir) | Where-Object { Test-Path $_ }
$env:PATH = ($extraPaths -join ";") + ";" + $env:PATH

$cFree = [math]::Round((Get-PSDrive C).Free / 1GB, 2)
$gFree = [math]::Round((Get-PSDrive G).Free / 1GB, 2)
Write-Host "[env.ps1] Study caches locked to $CacheRoot | Free -> C: ${cFree} GB, G: ${gFree} GB" -ForegroundColor Cyan
