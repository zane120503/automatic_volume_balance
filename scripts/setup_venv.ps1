param(
    [string]$Python = "python",
    [string]$VenvPath = ".venv"
)

Write-Host "[+] Creating virtualenv at $VenvPath"
& $Python -m venv $VenvPath

$activate = Join-Path $VenvPath "Scripts/Activate.ps1"
. $activate

Write-Host "[+] Installing dependencies"
python -m pip install --upgrade pip
pip install -r requirements.txt

Write-Host "[OK] Done. Activate with: .\$VenvPath\Scripts\Activate.ps1"
