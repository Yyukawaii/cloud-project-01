# pull-backup.ps1 - pull the newest server backup batch to this PC
$Server = "ubuntu@43.155.26.57"
$LocalDir = "D:\AI\muse\backups-offsite"
New-Item -ItemType Directory -Force -Path $LocalDir | Out-Null

# Find the newest backup batch stamp (filenames carry YYYYMMDD-HHMMSS)
$latest = ssh $Server "ls ~/backups/project-*.tar.gz | tail -1"
if (-not $latest) { Write-Host "No server backup found - check SSH."; exit 1 }
$stamp = [regex]::Match($latest, '\d{8}-\d{6}').Value
Write-Host "Newest backup batch: $stamp"

$files = ssh $Server "ls ~/backups/*-$stamp.*"
# Skip registry_data: images are rebuilt by CI from git, so the registry is
# reproducible - and it is hundreds of MB, too big for a weekly pull.
$files = $files | Where-Object { $_ -notmatch 'registry_data' }
foreach ($f in $files) {
    $name = ($f -split '/')[-1]
    Write-Host "Downloading $name ..."
    scp "${Server}:$f" "$LocalDir\$name"
}
Write-Host "Done. Local copies:"
Get-ChildItem "$LocalDir\*-$stamp.*" | Select-Object Name, Length
