# Movie Club - Snapshot Windows Drive
# Run this from PowerShell in your project directory

# Find python executable
$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) {
    $pythonCmd = Get-Command python3 -ErrorAction SilentlyContinue
}

if (-not $pythonCmd) {
    Write-Host "Error: Python not found in PATH" -ForegroundColor Red
    Write-Host "Make sure Python is installed and added to your PATH"
    exit 1
}

# Run snapshot
$sourcePath = "E:\Videos\MovieLibrary"
$outputFile = "data/drive_snapshot.json"

Write-Host "Scanning: $sourcePath" -ForegroundColor Cyan
Write-Host "Output: $outputFile`n" -ForegroundColor Cyan

& python snapshot_drive.py $sourcePath $outputFile

if ($LASTEXITCODE -eq 0) {
    Write-Host "`n✓ Snapshot created successfully!" -ForegroundColor Green
    Write-Host "You can now run: python -m movie_club.cli analyze-snapshot" -ForegroundColor Green
} else {
    Write-Host "`n✗ Snapshot failed" -ForegroundColor Red
    exit 1
}
