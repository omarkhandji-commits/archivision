Write-Host "========================================" -ForegroundColor Cyan
Write-Host "TEST COMPLET ARCHIVISION - Instance actuelle" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

# Test 1: Page projet 31
Write-Host "[1] Testing http://localhost:3001/projets/31" -ForegroundColor Yellow
Write-Host "    Waiting for page load (simulating hydration)..." -ForegroundColor Gray

Start-Sleep -Seconds 3

try {
    $pageResponse = Invoke-WebRequest -Uri "http://localhost:3001/projets/31" -UseBasicParsing -ErrorAction Stop
    Write-Host "    ✓ Page loads: HTTP $($pageResponse.StatusCode)" -ForegroundColor Green
    
    $html = $pageResponse.Content
    
    # Check for fallback message
    if ($html -match 'Aucun rendu') {
        Write-Host "    ✗ Shows: 'Aucun rendu complété' (FALLBACK)" -ForegroundColor Red
        Write-Host "      → Slider is NOT visible" -ForegroundColor Red
    }
    
    # Check for slider elements
    if ($html -match 'type="range"') {
        Write-Host "    ✓ SLIDER FOUND: Range input detected" -ForegroundColor Green
    } else {
        Write-Host "    ✗ NO SLIDER: No range input in HTML" -ForegroundColor Red
    }
    
    # Check for images
    if ($html -match '<img') {
        Write-Host "    ✓ Images detected in HTML" -ForegroundColor Green
    } else {
        Write-Host "    ⚠  No <img> tags in initial HTML" -ForegroundColor Yellow
    }
    
    # Check for project name
    if ($html -match 'Test Archivision API') {
        Write-Host "    ✓ Project name appears in HTML" -ForegroundColor Green
    } elseif ($html -match 'Chargement') {
        Write-Host "    ⚠  Shows 'Chargement...' (still loading)" -ForegroundColor Yellow
    }
    
} catch {
    Write-Host "    ✗ ERROR: $_" -ForegroundColor Red
}

# Test 2: Backend API for project 31
Write-Host "`n[2] Testing Backend API for project 31" -ForegroundColor Yellow

try {
    $genResponse = Invoke-WebRequest -Uri "http://127.0.0.1:8010/api/generations/project/31" -UseBasicParsing
    $genData = $genResponse.Content | ConvertFrom-Json
    
    if ($genData.success -and $genData.data.Count -gt 0) {
        $completed = $genData.data | Where-Object { $_.status -eq 'completed' -and $_.output_path }
        if ($completed) {
            Write-Host "    ✓ Backend has COMPLETED render (ID: $($completed.id))" -ForegroundColor Green
            Write-Host "      Input: $($completed.input_path)" -ForegroundColor Gray
            Write-Host "      Output: $($completed.output_path)" -ForegroundColor Gray
        } else {
            Write-Host "    ⚠  No completed render in backend" -ForegroundColor Yellow
        }
    }
} catch {
    Write-Host "    ✗ Backend API error: $_" -ForegroundColor Red
}

# Test 3: Homepage dashboard
Write-Host "`n[3] Testing http://localhost:3001 (Dashboard)" -ForegroundColor Yellow

Start-Sleep -Seconds 2

try {
    $homeResponse = Invoke-WebRequest -Uri "http://localhost:3001" -UseBasicParsing
    Write-Host "    ✓ Homepage loads: HTTP $($homeResponse.StatusCode)" -ForegroundColor Green
    
    $homeHtml = $homeResponse.Content
    
    # Check for status badges (these are client-rendered)
    if ($homeHtml -match 'TERMINE|EN COURS|EN ATTENTE') {
        Write-Host "    ✓ Status badges found in HTML" -ForegroundColor Green
    } else {
        Write-Host "    ⚠  Status badges not in initial HTML (client-side render)" -ForegroundColor Yellow
    }
    
    # Check for project section
    if ($homeHtml -match 'Projets.*cents|Recent') {
        Write-Host "    ✓ Recent projects section present" -ForegroundColor Green
    }
    
} catch {
    Write-Host "    ✗ Homepage error: $_" -ForegroundColor Red
}

# Test 4: Backend dashboard API
Write-Host "`n[4] Testing Backend Dashboard API" -ForegroundColor Yellow

try {
    $dashResponse = Invoke-WebRequest -Uri "http://127.0.0.1:8010/api/dashboard/overview" -UseBasicParsing
    $dashData = $dashResponse.Content | ConvertFrom-Json
    
    if ($dashData.success) {
        Write-Host "    ✓ Dashboard API works" -ForegroundColor Green
        Write-Host "      Recent projects:" -ForegroundColor Gray
        foreach ($proj in $dashData.data.recentProjects) {
            $color = switch ($proj.status) {
                "TERMINE" { "Green" }
                "EN COURS" { "Cyan" }
                default { "Gray" }
            }
            Write-Host "      - ID $($proj.id): $($proj.status)" -ForegroundColor $color
        }
    }
} catch {
    Write-Host "    ✗ Dashboard API error: $_" -ForegroundColor Red
}

# Final summary
Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "RÉSUMÉ FINAL" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

Write-Host "`nVerification visuelle requise dans le navigateur:" -ForegroundColor Yellow
Write-Host "1. Ouvrir: http://localhost:3001/projets/31" -ForegroundColor White
Write-Host "   -> Le slider avant/apres s'affiche-t-il ?" -ForegroundColor White
Write-Host "2. Ouvrir: http://localhost:3001" -ForegroundColor White
Write-Host "   -> Les badges de statut sont-ils visibles apres chargement ?" -ForegroundColor White
Write-Host "3. Ouvrir la Console (F12) pour voir les erreurs JavaScript" -ForegroundColor White
