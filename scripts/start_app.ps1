# 启动 Streamlit 应用（所有缓存/临时目录指向 D 盘）
#   powershell -ExecutionPolicy Bypass -File scripts\start_app.ps1
param(
    [int]$Port = 8501,
    [switch]$NoBrowser
)

$root = Split-Path -Parent $PSScriptRoot
$env:TMP = "D:\churn_tmp"
$env:TEMP = "D:\churn_tmp"
$env:JOBLIB_TEMP_FOLDER = "D:\churn_tmp"
$env:STREAMLIT_BROWSER_GATHER_USAGE_STATS = "false"
if (-not (Test-Path "D:\churn_tmp")) { New-Item -ItemType Directory -Path "D:\churn_tmp" | Out-Null }

Set-Location $root

# MySQL 没起就先起（应用有 CSV 兜底，所以起不来也不阻塞）
$listening = Test-NetConnection -ComputerName 127.0.0.1 -Port 3307 -InformationLevel Quiet -WarningAction SilentlyContinue
if (-not $listening) {
    Write-Host "[info] 3307 未监听，尝试启动 MySQL..." -ForegroundColor Yellow
    & "$PSScriptRoot\mysql_start.ps1"
}

$browserFlag = if ($NoBrowser) { "false" } else { "true" }
Write-Host "[info] 启动 Streamlit: http://localhost:$Port" -ForegroundColor Green
& "$root\.venv\Scripts\python.exe" -m streamlit run "src/app/app.py" `
    --server.port $Port `
    --server.headless true `
    --browser.gatherUsageStats false
