# Gera dist\caderno-krita-<versao>-setup.exe. Requer o Inno Setup 6.
$ErrorActionPreference = 'Stop'
$raiz = Split-Path $PSScriptRoot
$init = Get-Content (Join-Path $raiz 'plugin\kritacaderno\__init__.py') -Raw
if ($init -notmatch '__version__ = "([\d.]+)"') { throw 'Versão não encontrada em __init__.py' }
$versao = $Matches[1]
$iscc = "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw 'Inno Setup 6 não encontrado: winget install JRSoftware.InnoSetup' }
& $iscc /Qp "/DVersao=$versao" (Join-Path $PSScriptRoot 'caderno.iss')
if ($LASTEXITCODE) { throw "O compilador falhou ($LASTEXITCODE)" }
Join-Path $raiz "dist\caderno-krita-$versao-setup.exe"
