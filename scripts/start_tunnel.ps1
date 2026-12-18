# 临时公网地址（Cloudflare 快速隧道）
#
# 用途：给面试官/同学一个不用装环境的访问链接。命令行一开就有，Ctrl+C 即失效。
# 前提：应用已在 8501 上跑起来（先执行 scripts\start_app.ps1 -NoBrowser）
#
# 用法：
#   .\scripts\start_tunnel.ps1                 # 打印公网地址，前台阻塞
#   .\scripts\start_tunnel.ps1 -Download       # 本机没有 cloudflared 时先下载
#
# 注意：trycloudflare.com 的地址是随机的、临时的，进程关掉就失效；
# 它不保证 SLA，别拿去跑真实业务。要长期地址请用 Cloudflare 命名隧道或部署到云主机。

param(
    [switch]$Download,
    [int]$Port = 8501
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$exe = Join-Path $root ".tools\cloudflared.exe"

if (-not (Test-Path $exe)) {
    if (-not $Download) {
        Write-Host "未找到 .tools\cloudflared.exe，加 -Download 参数自动下载。"
        exit 1
    }
    Write-Host "下载 cloudflared ..."
    $ProgressPreference = "SilentlyContinue"
    New-Item -ItemType Directory -Force (Split-Path $exe) | Out-Null
    Invoke-WebRequest -Uri "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe" -OutFile $exe
}

# 先确认应用活着，否则隧道起来了也是 502
try {
    $r = Invoke-WebRequest -Uri "http://127.0.0.1:$Port/_stcore/health" -TimeoutSec 5
    Write-Host "应用健康检查：$($r.StatusCode) $($r.Content)"
} catch {
    Write-Host "应用没在 127.0.0.1:$Port 上跑，先执行 scripts\start_app.ps1 -NoBrowser"
    exit 1
}

Write-Host "启动隧道，公网地址会打印在下面的输出里（形如 https://xxx-xxx.trycloudflare.com）..."
& $exe tunnel --url "http://127.0.0.1:$Port" --no-autoupdate
