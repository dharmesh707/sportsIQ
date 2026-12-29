param(
    [string]$CsvPath = ".\clips.csv",
    [string]$OutDir  = ".\trimmed_clips",
    [switch]$RunRTMPose
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path $OutDir)) {
    New-Item -ItemType Directory -Path $OutDir | Out-Null
}

$clips = Import-Csv -Path $CsvPath

foreach ($row in $clips) {
    if ($row.permitted.Trim().ToLower() -ne "true") {
        Write-Host "[SKIP] $($row.clip_id) (permitted=false)" -ForegroundColor DarkGray
        continue
    }

    $outFile = Join-Path $OutDir "$($row.clip_id).mp4"
    if (Test-Path $outFile) {
        Write-Host "[EXISTS] $outFile" -ForegroundColor Yellow
        continue
    }

    $section = "*$($row.start)-$($row.end)"
    Write-Host "[FETCH] $($row.clip_id) ($section)..." -ForegroundColor Cyan

    yt-dlp `
        --no-playlist `
        -f "bv*[vcodec^=avc1]/bv*" `
        -S "res:1080,fps" `
        --download-sections $section `
        --force-keyframes-at-cuts `
        --downloader-args "ffmpeg_o:-crf 18 -preset fast" `
        --merge-output-format mp4 `
        -o $outFile `
        $row.url
}

Write-Host "`n--- Extracted Clip Verification ---" -ForegroundColor Green
Get-ChildItem -Path $OutDir -Filter "*.mp4" | ForEach-Object {
    $info = ffprobe -v error -select_streams v:0 `
        -show_entries stream=width,height,r_frame_rate,nb_frames `
        -of csv=p=0 $_.FullName
    Write-Host "$($_.Name): $info"
}

if ($RunRTMPose) {
    Write-Host "`n--- Running RTMPose Extraction & Transformer Export ---" -ForegroundColor Green
    python .\extract_smash_rtmpose.py
}
