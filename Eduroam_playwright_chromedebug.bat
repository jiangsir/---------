@echo off
chcp 65001 >nul
echo 正在關閉現有的 Chrome 程序...
taskkill /f /im chrome.exe >nul 2>&1

echo 等待 2 秒...
timeout /t 2 /nobreak >nul

echo 啟動 Chrome 調試模式...
start "" "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="%USERPROFILE%\ChromeDebug"

echo Chrome 調試模式已啟動
echo 請等待 3 秒讓瀏覽器完全啟動...
timeout /t 3 /nobreak >nul

echo 測試連線...
REM 使用 PowerShell 代替 curl 進行連線測試
powershell -Command "try { $response = Invoke-WebRequest -Uri 'http://localhost:9222' -TimeoutSec 5 -ErrorAction Stop; Write-Host '調試端口連線成功！' } catch { Write-Host '調試端口連線失敗，請檢查瀏覽器是否正確啟動' }"

pause