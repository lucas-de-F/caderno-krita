# Instala ou atualiza o plugin no Krita. Rode com o Krita fechado.
$ErrorActionPreference = 'Stop'
if (Get-Process krita -ErrorAction SilentlyContinue) { throw 'Feche o Krita antes de instalar.' }

$origem = Join-Path $PSScriptRoot 'plugin'
$pykrita = Join-Path $env:APPDATA 'krita\pykrita'
$acoes = Join-Path $env:APPDATA 'krita\actions'
New-Item -ItemType Directory -Force $pykrita, $acoes | Out-Null

$ligacao = Join-Path $pykrita 'kritacaderno'
if ((Test-Path $ligacao) -and -not ((Get-Item $ligacao -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
    throw 'Já há uma cópia instalada pelo instalador .exe. Desinstale-a pelo Windows antes de usar o código-fonte.'
}
if (-not (Test-Path $ligacao)) {
    New-Item -ItemType Junction -Path $ligacao -Target (Join-Path $origem 'kritacaderno') | Out-Null
}
Copy-Item (Join-Path $origem 'kritacaderno.desktop') $pykrita -Force
Copy-Item (Join-Path $origem 'kritacaderno.action') $acoes -Force

# Ativa o plugin (equivale a marcar em Configurações > Gerenciador de plugins Python)
$rc = Join-Path $env:LOCALAPPDATA 'kritarc'
$texto = if (Test-Path $rc) { [IO.File]::ReadAllText($rc) } else { '' }
if ($texto -match '(?m)^enable_kritacaderno=') {
    $texto = $texto -replace '(?m)^enable_kritacaderno=\w+', 'enable_kritacaderno=true'
} elseif ($texto -match '(?m)^\[python\]\r?$') {
    $texto = $texto -replace '(?m)^(\[python\])(\r?)$', "`$1`$2`nenable_kritacaderno=true`$2"
} else {
    $texto += "`r`n[python]`r`nenable_kritacaderno=true`r`n"
}
[IO.File]::WriteAllText($rc, $texto, (New-Object System.Text.UTF8Encoding $false))
'Plugin instalado. Abra o Krita.'
