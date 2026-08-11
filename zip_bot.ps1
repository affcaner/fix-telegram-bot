$desktop = [Environment]::GetFolderPath('Desktop')
$zipPath = Join-Path $desktop "telegram-domain-boost-bot.zip"
$sourcePath = "C:\Users\radag\.gemini\antigravity-ide\scratch\telegram-domain-boost-bot\*"

Write-Host "Zipping Telegram Bot project files to Desktop..."
Compress-Archive -Path $sourcePath -DestinationPath $zipPath -Force
Write-Host "SUCCESS: Bot Zip file created at $zipPath"
