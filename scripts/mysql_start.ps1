# 启动项目专用 MySQL 实例（便携版，端口 3307，数据目录 D:\mysql_churn\data）
# 用法：powershell -ExecutionPolicy Bypass -File scripts\mysql_start.ps1
$ErrorActionPreference = "Stop"
$MySQLHome = "D:\mysql_churn"
$MySQLD    = Join-Path $MySQLHome "bin\mysqld.exe"
$MyIni     = Join-Path $MySQLHome "my.ini"
$MySQLExe  = Join-Path $MySQLHome "bin\mysql.exe"

if (-not (Test-Path $MySQLD)) { throw "未找到 mysqld：$MySQLD" }

# 已在运行则直接返回
$running = Get-Process mysqld -ErrorAction SilentlyContinue
if ($running) {
    Write-Output "MySQL 已在运行（PID: $($running.Id -join ',')），跳过启动。"
} else {
    Start-Process -FilePath $MySQLD -ArgumentList "--defaults-file=$MyIni" -WindowStyle Hidden | Out-Null
    Write-Output "正在启动 mysqld ..."
}

# 等待端口就绪
$ok = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep -Seconds 1
    try {
        & $MySQLExe -u root -P 3307 -h 127.0.0.1 --protocol=TCP -e "SELECT 1;" 2>$null | Out-Null
        if ($LASTEXITCODE -eq 0) { $ok = $true; break }
    } catch { }
}
if ($ok) {
    & $MySQLExe -u root -P 3307 -h 127.0.0.1 --protocol=TCP -e "SELECT VERSION() AS version, @@port AS port;" 2>&1
    Write-Output "MySQL 已就绪：127.0.0.1:3307"
} else {
    throw "MySQL 启动超时，请查看 D:\mysql_churn\data\*.err 日志"
}
