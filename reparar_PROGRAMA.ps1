$ErrorActionPreference = 'Stop'
$link = 'E:\PROJETOS\BIM - o Jarvis\PROGRAMA'
$destino = 'E:\PROJETOS\BIM - o Jarvis\ORIGEM_D_MY_AI\BIM'

$destinoResolvido = (Resolve-Path -LiteralPath $destino).Path
if (-not $destinoResolvido.StartsWith('E:\PROJETOS\BIM - o Jarvis\', [System.StringComparison]::OrdinalIgnoreCase)) {
    throw 'Destino recusado: fora da pasta do BIM.'
}
if (Test-Path -LiteralPath $link) {
    $item = Get-Item -LiteralPath $link -Force
    if (-not ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'PROGRAMA existe, mas não é um vínculo. Nada foi removido.'
    }
    Remove-Item -LiteralPath $link -Force
}
New-Item -ItemType Junction -Path $link -Target $destinoResolvido | Out-Null
$novo = Get-Item -LiteralPath $link -Force
[pscustomobject]@{ Caminho = $novo.FullName; Destino = $novo.Target; Tipo = $novo.LinkType }
