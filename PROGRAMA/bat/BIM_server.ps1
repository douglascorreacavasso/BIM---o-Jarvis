param([int]$Port = 8470)
$root = Split-Path -Parent $PSScriptRoot
$mime = @{ ".html"="text/html; charset=utf-8"; ".css"="text/css; charset=utf-8"; ".js"="application/javascript; charset=utf-8";
  ".json"="application/json"; ".svg"="image/svg+xml"; ".png"="image/png"; ".jpg"="image/jpeg"; ".jpeg"="image/jpeg";
  ".gif"="image/gif"; ".ico"="image/x-icon"; ".md"="text/plain; charset=utf-8"; ".txt"="text/plain; charset=utf-8";
  ".bat"="text/plain; charset=utf-8"; ".jsonl"="text/plain; charset=utf-8"; ".py"="text/plain; charset=utf-8";
  ".docx"="application/octet-stream"; ".woff2"="font/woff2" }
$listener = New-Object System.Net.HttpListener
$listener.Prefixes.Add("http://localhost:$Port/")
try { $listener.Start() } catch { Write-Host "Porta $Port ocupada."; exit 1 }
Write-Host "BIM servindo $root em http://localhost:$Port/"
while ($listener.IsListening) {
  try {
    $ctx = $listener.GetContext()
    $path = [Uri]::UnescapeDataString($ctx.Request.Url.AbsolutePath.TrimStart('/'))
    if ([string]::IsNullOrWhiteSpace($path)) { $path = "conversa_orbital/index.html" }
    $full = Join-Path $root $path
    $rootFull = (Resolve-Path $root).Path
    $ok = $false
    if (Test-Path $full -PathType Leaf) {
      $fileFull = (Resolve-Path $full).Path
      if ($fileFull.StartsWith($rootFull)) { $ok = $true }
    }
    if ($ok) {
      $bytes = [IO.File]::ReadAllBytes($full)
      $ext = [IO.Path]::GetExtension($full).ToLower()
      $ctx.Response.ContentType = if ($mime.ContainsKey($ext)) { $mime[$ext] } else { "application/octet-stream" }
      $ctx.Response.ContentLength64 = $bytes.Length
      $ctx.Response.OutputStream.Write($bytes, 0, $bytes.Length)
    } else {
      $ctx.Response.StatusCode = 404
      $msg = [Text.Encoding]::UTF8.GetBytes("404")
      $ctx.Response.OutputStream.Write($msg, 0, $msg.Length)
    }
    $ctx.Response.Close()
  } catch { }
}
