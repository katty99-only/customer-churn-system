# 关闭项目专用 MySQL 实例（优雅关闭，避免 InnoDB 恢复）
# 用法：powershell -ExecutionPolicy Bypass -File scripts\mysql_stop.ps1
$MySQLExe = "D:\mysql_churn\bin\mysqladmin.exe"

$p = Get-Process mysqld -ErrorAction SilentlyContinue
if (-not $p) { Write-Output "MySQL 未在运行。"; exit 0 }

if (Test-Path $MySQLExe) {
    & $MySQLExe -u root -P 3307 -h 127.0.0.1 --protocol=TCP shutdown 2>&1 | Out-Null
}
Start-Sleep -Seconds 3
$p = Get-Process mysqld -ErrorAction SilentlyContinue
if ($p) {
    Write-Output "优雅关闭未生效，强制结束 PID $($p.Id -join ',')"
    $p | Stop-Process -Force
    Start-Sleep -Seconds 2
}
Write-Output "MySQL 已停止。"
