Write-Host "Testing current page rendering..." -ForegroundColor Cyan

Start-Sleep -Seconds 2

$response = Invoke-WebRequest -Uri "http://localhost:3001/projets/31" -UseBasicParsing
$html = $response.Content

Write-Host "`nStatus: $($response.StatusCode)" -ForegroundColor Green

# Check what the page shows
if ($html -match 'Aucun rendu') {
    Write-Host "`n*** PAGE SHOWS: 'Aucun rendu complActAc pour le moment' ***" -ForegroundColor Red
    Write-Host "This is the FALLBACK message - slider is NOT showing" -ForegroundColor Red
} elseif ($html -match 'Historique des rendus') {
    Write-Host "`nPAGE HAS: 'Historique des rendus' section" -ForegroundColor Green
    
    if ($html -match 'slider|range|BeforeAfter') {
        Write-Host "SLIDER DETECTED: Component appears in HTML" -ForegroundColor Green
    } else {
        Write-Host "NO SLIDER: Only section title visible" -ForegroundColor Yellow
    }
}

# Check for input range slider
if ($html -match 'type="range"') {
    Write-Host "`n✓ Range input slider found in HTML" -ForegroundColor Green
} else {
    Write-Host "`n✗ No range input slider in HTML" -ForegroundColor Red
}

# Check for image elements
if ($html -match '<img') {
    Write-Host "`n✓ Image tags found in HTML" -ForegroundColor Green
} else {
    Write-Host "`n✗ No img tags found in HTML" -ForegroundColor Yellow
}
