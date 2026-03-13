$API_BASE = "http://localhost:8010/api"
$FILES_BASE = "http://127.0.0.1:8010"
$projectId = 31

Write-Host "Testing exact frontend logic...`n" -ForegroundColor Cyan

try {
    $response = Invoke-WebRequest -Uri "$API_BASE/generations/project/$projectId" -UseBasicParsing
    $json = $response.Content | ConvertFrom-Json
    $generations = $json.data
    
    Write-Host "Generations fetched: $($generations.Count)" -ForegroundColor Green
    
    $latestCompleted = $generations | Where-Object { $_.status -eq "completed" -and $_.output_path } | Select-Object -First 1
    
    if ($latestCompleted) {
        Write-Host "`nLatest completed:" -ForegroundColor Yellow
        Write-Host "  ID: $($latestCompleted.id)"
        Write-Host "  Status: $($latestCompleted.status)"
        Write-Host "  Input: $($latestCompleted.input_path)"
        Write-Host "  Output: $($latestCompleted.output_path)"
        
        $inputFile = ($latestCompleted.input_path -split '[\\/]')[-1]
        $outputFile = ($latestCompleted.output_path -split '[\\/]')[-1]
        
        $beforeUrl = $null
        if ($latestCompleted.input_path -match 'uploads') {
            $beforeUrl = "$FILES_BASE/files/uploads/$inputFile"
        }
        
        $afterUrl = $null
        if ($latestCompleted.output_path) {
            if ($latestCompleted.output_path -match '^http') {
                $afterUrl = $latestCompleted.output_path
            } else {
                $afterUrl = "$FILES_BASE/files/results/$outputFile"
            }
        }
        
        Write-Host "`nComputed URLs:" -ForegroundColor Yellow
        Write-Host "  Before: $beforeUrl"
        Write-Host "  After: $afterUrl"
        
        Write-Host "`nConditions:" -ForegroundColor Yellow
        Write-Host "  latestCompleted: $($null -ne $latestCompleted)"
        Write-Host "  beforeUrl: $($null -ne $beforeUrl)"
        Write-Host "  afterUrl: $($null -ne $afterUrl)"
        
        $allTrue = ($null -ne $latestCompleted) -and ($null -ne $beforeUrl) -and ($null -ne $afterUrl)
        Write-Host "  ALL TRUE: $allTrue"
        
        if ($allTrue) {
            Write-Host "`n==> Should display: SLIDER" -ForegroundColor Green -BackgroundColor Black
        } else {
            Write-Host "`n==> Should display: 'Aucun rendu complete' message" -ForegroundColor Red -BackgroundColor Black
        }
        
        # Test if images are accessible
        Write-Host "`nTesting image accessibility:" -ForegroundColor Cyan
        if ($beforeUrl) {
            try {
                $r = Invoke-WebRequest -Uri $beforeUrl -Method Head -UseBasicParsing -ErrorAction Stop
                Write-Host "  Before image: OK ($($r.StatusCode))" -ForegroundColor Green
            } catch {
                Write-Host "  Before image: ERROR - $_" -ForegroundColor Red
            }
        }
        if ($afterUrl) {
            try {
                $r = Invoke-WebRequest -Uri $afterUrl -Method Head -UseBasicParsing -ErrorAction Stop
                Write-Host "  After image: OK ($($r.StatusCode))" -ForegroundColor Green
            } catch {
                Write-Host "  After image: ERROR - $_" -ForegroundColor Red
            }
        }
    } else {
        Write-Host "`nNo completed generation found" -ForegroundColor Red
        Write-Host "==> Should display: 'Aucun rendu complete' message" -ForegroundColor Red
    }
} catch {
    Write-Host "Error: $_" -ForegroundColor Red
}
