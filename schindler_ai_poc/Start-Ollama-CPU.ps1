# ------------------------------
# Ollama CPU-only startup script
# Waits until server is ready
# ------------------------------

# Force CPU mode permanently for this session
$env:OLLAMA_NO_GPU = "1"
setx OLLAMA_NO_GPU 1
Write-Host "OLLAMA_NO_GPU set to 1 (CPU-only mode)."

# Kill any existing Ollama processes
$processes = Get-Process -Name "ollama","ollama app" -ErrorAction SilentlyContinue
if ($processes) {
    Write-Host "Stopping existing Ollama processes..."
    $processes | ForEach-Object { Stop-Process -Id $_.Id -Force }
    Start-Sleep -Seconds 2
} else {
    Write-Host "No existing Ollama processes running."
}

# Confirm port 11434 is free
$portCheck = netstat -ano | findstr :11434
if ($portCheck) {
    Write-Host "Warning: Port 11434 is still in use. Make sure nothing else is using it."
} else {
    Write-Host "Port 11434 is free."
}

# Start Ollama serve in CPU-only mode
$ollamaPath = "C:\Users\mcpll\AppData\Local\Programs\Ollama\ollama.exe"
Write-Host "Starting Ollama in CPU-only mode..."
$process = Start-Process -FilePath $ollamaPath -ArgumentList "serve" -PassThru

# Wait until server is ready
Write-Host "Waiting for Ollama server to be ready..."
$ready = $false
while (-not $ready) {
    Start-Sleep -Seconds 2
    try {
        $response = Invoke-WebRequest -Uri http://127.0.0.1:11434/v1/models -UseBasicParsing -TimeoutSec 2
        if ($response.StatusCode -eq 200) {
            $ready = $true
        }
    } catch {
        # Server not ready yet, keep waiting
    }
}

Write-Host "✅ Ollama server is ready on CPU-only mode. You can now open a new PowerShell window and run your models."
