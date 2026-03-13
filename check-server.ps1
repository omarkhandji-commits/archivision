Write-Host "Checking server and config status..." -ForegroundColor Cyan

$processInfo = Get-Process -Id 2176 -ErrorAction SilentlyContinue
if ($processInfo) {
    $startTime = $processInfo.StartTime
    $configPath = "c:\Users\Administrator\OneDrive\Desktop\agent archidep\Archivision\frontend\next.config.ts"
    $configModified = (Get-Item $configPath).LastWriteTime
    
    Write-Host "`nServer started: $startTime"
    Write-Host "Config modified: $configModified"
    
    if ($configModified -gt $startTime) {
        Write-Host "`n*** CONFIG CHANGED AFTER SERVER START ***" -ForegroundColor Yellow
        Write-Host "Next.js server needs restart to apply image config changes" -ForegroundColor Yellow
    } else {
        Write-Host "`nConfig OK - was modified before server start" -ForegroundColor Green
    }
} else {
    Write-Host "Process 2176 not found" -ForegroundColor Red
}
