<#
.SYNOPSIS
    Build Alfred Windows Installer (NSIS)

.DESCRIPTION
    This script builds a Windows installer for Alfred using NSIS (Nullsoft Scriptable Install System).
    It creates a portable distribution and an NSIS installer.

.REQUIREMENTS
    - NSIS 3.x installed (https://nsis.sourceforge.io/Download)
    - Python 3.11+ with uv
    - Node.js 20+ with npm

.EXAMPLE
    .\build_installer.ps1
    .\build_installer.ps1 -Version "0.1.0" -OutputDir "dist"
#>

param(
    [string]$Version = "0.1.0",
    [string]$OutputDir = "dist",
    [switch]$SkipBuild,
    [switch]$PortableOnly
)

$ErrorActionPreference = "Stop"

# Get script directory (works when run as script)
$ScriptDir = if ($MyInvocation.MyCommand.Definition) { 
    Split-Path -Parent $MyInvocation.MyCommand.Definition 
} else { 
    (Get-Location).Path 
}

Write-Host "=== Alfred Installer Builder ===" -ForegroundColor Cyan
Write-Host "Version: $Version" -ForegroundColor Gray
Write-Host "Output: $OutputDir" -ForegroundColor Gray
Write-Host "ScriptDir: $ScriptDir" -ForegroundColor Gray
Write-Host ""

# Check prerequisites
function Check-Prerequisites {
    Write-Host "Comprobando requisitos..." -ForegroundColor Yellow
    
    # Check NSIS (only required for installer, not portable)
    $nsisPath = Get-Command "makensis.exe" -ErrorAction SilentlyContinue
    if (-not $nsisPath) {
        # Try common install locations
        $possiblePaths = @(
            "C:\Program Files (x86)\NSIS\makensis.exe",
            "C:\Program Files\NSIS\makensis.exe",
            "$env:ProgramFiles\NSIS\makensis.exe",
            "$env:ProgramFiles(x86)\NSIS\makensis.exe"
        )
        foreach ($path in $possiblePaths) {
            if (Test-Path $path) {
                $nsisPath = $path
                break
            }
        }
    }
    
    if (-not $nsisPath) {
        if ($PortableOnly) {
            Write-Host "  NSIS: No requerido (solo portable)" -ForegroundColor Yellow
        } else {
            Write-Warning "NSIS no encontrado. Instala desde: https://nsis.sourceforge.io/Download"
            Write-Host "  Chocolatey: choco install nsis" -ForegroundColor Gray
            Write-Host "  Winget: winget install NSIS.NSIS" -ForegroundColor Gray
            return $false
        }
    } else {
        Write-Host "  NSIS: $nsisPath" -ForegroundColor Green
    }
    
    # Check Python
    $pythonPath = Get-Command "python.exe" -ErrorAction SilentlyContinue
    if (-not $pythonPath) {
        Write-Warning "Python no encontrado en PATH"
        return $false
    }
    $pyVersion = python --version
    Write-Host "  Python: $pyVersion" -ForegroundColor Green
    
    # Check uv
    $uvPath = Get-Command "uv.exe" -ErrorAction SilentlyContinue
    if (-not $uvPath) {
        Write-Warning "uv no encontrado. Instala con: pip install uv"
        return $false
    }
    Write-Host "  uv: $uvPath" -ForegroundColor Green
    
    # Check Node.js
    $nodePath = Get-Command "node.exe" -ErrorAction SilentlyContinue
    if (-not $nodePath) {
        Write-Warning "Node.js no encontrado"
        return $false
    }
    $nodeVersion = node --version
    Write-Host "  Node.js: $nodeVersion" -ForegroundColor Green
    
    # Check npm
    $npmPath = Get-Command "npm.cmd" -ErrorAction SilentlyContinue
    if (-not $npmPath) {
        Write-Warning "npm no encontrado"
        return $false
    }
    Write-Host "  npm: $npmPath" -ForegroundColor Green
    
    return $true
}

# Build backend
function Build-Backend {
    Write-Host "`nConstruyendo backend Python..." -ForegroundColor Yellow
    
    Set-Location "$ScriptDir\backend"
    
    # Install dependencies
    Write-Host "  Instalando dependencias..." -ForegroundColor Gray
    uv sync --extra voice --extra local-llm
    
    # Build wheel
    Write-Host "  Construyendo wheel..." -ForegroundColor Gray
    uv build --wheel
    
    Set-Location "$ScriptDir"
    Write-Host "  Backend OK" -ForegroundColor Green
}

# Build frontend
function Build-Frontend {
    Write-Host "`nConstruyendo frontend React..." -ForegroundColor Yellow
    
    Set-Location "$ScriptDir\frontend"
    
    # Install dependencies
    Write-Host "  Instalando dependencias..." -ForegroundColor Gray
    npm ci
    
    # Build production
    Write-Host "  Compilando..." -ForegroundColor Gray
    npm run build
    
    Set-Location "$ScriptDir"
    Write-Host "  Frontend OK" -ForegroundColor Green
}

# Create portable distribution
function Create-Portable {
    Write-Host "`nCreando distribución portable..." -ForegroundColor Yellow
    
    $portableDir = "$OutputDir\Alfred_Portable_$Version"
    if (Test-Path $portableDir) {
        Remove-Item -Recurse -Force $portableDir
    }
    New-Item -ItemType Directory -Path $portableDir | Out-Null
    
    # Copy backend source
    Write-Host "  Copiando backend..." -ForegroundColor Gray
    Copy-Item "$ScriptDir\backend\src" "$portableDir\backend\src" -Recurse -Force
    Copy-Item "$ScriptDir\pyproject.toml" "$portableDir\backend\pyproject.toml"
    Copy-Item "$ScriptDir\uv.lock" "$portableDir\backend\uv.lock"
    
    # Copy frontend build
    Write-Host "  Copiando frontend..." -ForegroundColor Gray
    Copy-Item "$ScriptDir\frontend\dist" "$portableDir\frontend\dist" -Recurse -Force
    
    # Copy assets
    Write-Host "  Copiando assets..." -ForegroundColor Gray
    Copy-Item "$ScriptDir\assets" "$portableDir\assets" -Recurse -Force
    
    # Copy config and scripts
    Copy-Item "$ScriptDir\.env.example" "$portableDir\.env.example"
    Copy-Item "$ScriptDir\README.md" "$portableDir\README.md"
    if (Test-Path "$ScriptDir\LICENSE") { Copy-Item "$ScriptDir\LICENSE" "$portableDir\LICENSE" }
    Copy-Item "$ScriptDir\scripts" "$portableDir\scripts" -Recurse -Force
    Copy-Item "$ScriptDir\Start Alfred.cmd" "$portableDir\Start Alfred.cmd"
    
    # Create .env from example
    Copy-Item "$portableDir\.env.example" "$portableDir\.env"
    
    # Create launcher batch file
    $launcher = @"
@echo off
chcp 65001 >nul
title Alfred - Iniciando...
cd /d "%~dp0"
call backend\uv run python -m alfred.server
"@
    Set-Content -Path "$portableDir\Alfred.cmd" -Value $launcher -Encoding UTF8
    
    # Create README for portable
    $portableReadme = @"
# Alfred Portable $Version

## Uso rápido

1. Edita `.env` con tus claves API:
   - `PORCUPINE_ACCESS_KEY` (wake word "Alfred")
   - `LLM_API_KEY` (OpenRouter/NVIDIA/OpenAI)
   - `TELEGRAM_BOT_TOKEN` (opcional)

2. Ejecuta `Alfred.cmd`

3. Abre http://localhost:4173 (o el puerto que indique la consola)

## Requisitos
- Python 3.11+
- uv (se instala automáticamente: `pip install uv`)

## Más info
Ver `README.md` completo en el directorio raíz.
"@
    Set-Content -Path "$portableDir\README_PORTABLE.md" -Value $portableReadme -Encoding UTF8
    
    Write-Host "  Portable creado en: $portableDir" -ForegroundColor Green
    return $portableDir
}

# Build NSIS installer
function Build-NSIS {
    Write-Host "`nConstruyendo instalador NSIS..." -ForegroundColor Yellow
    
    $nsisScript = "$ScriptDir\installer.nsi"
    if (-not (Test-Path $nsisScript)) {
        Write-Error "No se encuentra $nsisScript"
        return $false
    }
    
    $outputExe = "$OutputDir\Alfred_Setup_$Version.exe"
    
    Write-Host "  Ejecutando makensis..." -ForegroundColor Gray
    $result = & makensis.exe `
        /DVERSION="$Version" `
        /DOUTPUTDIR="$OutputDir" `
        /DOUTFILE="$outputExe" `
        $nsisScript
    
    if ($LASTEXITCODE -eq 0) {
        Write-Host "  Instalador creado: $outputExe" -ForegroundColor Green
        return $true
    } else {
        Write-Error "Error construyendo instalador NSIS (código: $LASTEXITCODE)"
        return $false
    }
}

# Create ZIP archive
function Create-Zip {
    Write-Host "`nCreando archivo ZIP..." -ForegroundColor Yellow
    
    $zipPath = "$OutputDir\Alfred_Portable_$Version.zip"
    if (Test-Path $zipPath) { Remove-Item $zipPath }
    
    Compress-Archive -Path "$OutputDir\Alfred_Portable_$Version\*" -DestinationPath $zipPath -Force
    Write-Host "  ZIP creado: $zipPath" -ForegroundColor Green
}

# Main
try {
    if (-not (Check-Prerequisites)) {
        Write-Error "Requisitos no cumplidos. Instala las dependencias faltantes."
        exit 1
    }
    
    # Create output directory
    if (-not (Test-Path $OutputDir)) {
        New-Item -ItemType Directory -Path $OutputDir | Out-Null
    }
    
    if (-not $SkipBuild) {
        Build-Backend
        Build-Frontend
    } else {
        Write-Host "`nOmitiendo build (--SkipBuild)" -ForegroundColor Yellow
    }
    
    $portableDir = Create-Portable
    Create-Zip
    
    if (-not $PortableOnly) {
        Build-NSIS
    }
    
    Write-Host "`n=== Build completado ===" -ForegroundColor Cyan
    Write-Host "Directorio portable: $portableDir" -ForegroundColor Gray
    Write-Host "ZIP: $OutputDir\Alfred_Portable_$Version.zip" -ForegroundColor Gray
    if (-not $PortableOnly) {
        Write-Host "Instalador: $OutputDir\Alfred_Setup_$Version.exe" -ForegroundColor Gray
    }
    
} catch {
    Write-Error "Error: $_"
    exit 1
}