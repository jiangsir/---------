import re
import time
import subprocess
import os
from pathlib import Path
from playwright.sync_api import Playwright, sync_playwright, expect


def launch_chrome():
    """啟動 Chrome 調試模式"""
    print("正在關閉現有的 Chrome 程序...")
    os.system("taskkill /f /im chrome.exe >nul 2>&1")
    time.sleep(2)
    
    print("啟動 Chrome 調試模式...")
    chrome_path = r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"
    user_data_dir = os.path.expanduser(r"~\ChromeDebug")
    
    if not os.path.exists(chrome_path):
        # 嘗試另一個路徑
        chrome_path = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    
    subprocess.Popen([
        chrome_path,
        "--remote-debugging-port=9222",
        f"--user-data-dir={user_data_dir}"
    ])
    
    print("Chrome 已啟動，等待初始化...")
    time.sleep(4)
    print("✓ Chrome 調試模式已就緒\n")


def run(playwright: Playwright) -> None:
    # 啟動 Chrome
    launch_chrome()
    
    # 等待用戶完成登入
    print("=" * 60)
    print("請在打開的瀏覽器中完成以下步驟:")
    print("  1. 登入你的帳戶")
    print("  2. 打開要截圖的電子書")
    print("  3. 導航到第一頁（目錄或內容頁）")
    print("=" * 60)
    print("\n完成後，按 Enter 鍵繼續...\n")
    input()
    
    print("開始自動截圖和點擊...")
    print("=" * 60 + "\n")
    
    # 連接到已打開的瀏覽器（需要用 --remote-debugging-port=9222 啟動）
    try:
        browser = playwright.chromium.connect_over_cdp("http://localhost:9222")
        context = browser.contexts[0]  # 獲取第一個上下文
        
        # 列出所有打開的分頁
        print(f"瀏覽器中打開的分頁:")
        for i, p in enumerate(context.pages):
            print(f"  [{i}] {p.url}")
        
        # 尋找包含\"ebook\"或\"reader\"的分頁（電子書閱讀器）
        page = None
        for p in context.pages:
            if "ebook" in p.url.lower() or "reader" in p.url.lower() or "viewer" in p.url.lower():
                page = p
                break
        
        # 如果沒找到，嘗試找包含\"digitalmaster\"的分頁
        if not page:
            for p in context.pages:
                if "digitalmaster" in p.url:
                    # 檢查這個頁面是否有閱讀器的按鈕
                    if p.locator("#root-reader-tools-all-pc1").count() > 0:
                        page = p
                        break
        
        # 如果還是沒找到，就用第一個分頁
        if not page:
            page = context.pages[0]
        
        print(f"\n✓ 已連接到瀏覽器")
        print(f"使用分頁: {page.url}\n")
        
    except Exception as e:
        print(f"✗ 無法連接到瀏覽器: {e}")
        print("請確保用調試模式啟動了 Chrome")
        return
    
    # 建立截圖文件夾
    screenshot_dir = Path("screenshots")
    screenshot_dir.mkdir(exist_ok=True)
    
    # 初始化截圖計數
    screenshot_count = 0
    
    # 下一頁按鈕定位器（從錄製的代碼中獲取）
    next_button = page.locator("#root-reader-tools-all-pc1 > div:nth-child(10)")
    
    # 檢查按鈕是否存在
    print(f"檢查頁面上的按鈕...")
    if next_button.count() == 0:
        print(f"✗ 找不到'下一頁'按鈕!")
        print(f"當前URL: {page.url}")
        print(f"請確保已導航到電子書閱讀頁面")
        
        # 嘗試找其他可能的按鈕
        print(f"\n頁面上的所有 div 元素數量: {page.locator('div').count()}")
        print(f"頁面上的所有按鈕: {page.locator('button').count()}")
        
        # 檢查是否有包含"下一"文字的元素
        next_elements = page.locator(":has-text('下一')").count()
        print(f"包含'下一'文字的元素: {next_elements}")
        
        return
    
    print(f"✓ 找到'下一頁'按鈕")
    
    # 循環截圖和點擊下一頁，直到按鈕不可點擊
    max_consecutive_no_change = 2  # 連續2次沒有內容變化就停止
    no_change_count = 0
    
    while True:
        # 截圖
        screenshot_count += 1
        screenshot_path = screenshot_dir / f"page_{screenshot_count:04d}.png"
        page.screenshot(path=str(screenshot_path))
        print(f"已保存截圖: {screenshot_path}")
        
        # 獲取當前頁面的內容雜湊（用於檢測是否真的翻頁了）
        content_hash_before = page.evaluate("() => document.body.innerHTML.length")
        
        # 檢查下一頁按鈕是否可點擊
        try:
            # 等待按鈕可見
            next_button.wait_for(state="visible", timeout=5000)
            
            # 嘗試點擊
            next_button.click()
            print(f"已點擊下一頁 (第 {screenshot_count} 頁)")
            time.sleep(2)  # 等待頁面加載
            
            # 檢查內容是否改變
            content_hash_after = page.evaluate("() => document.body.innerHTML.length")
            
            if content_hash_before == content_hash_after:
                no_change_count += 1
                print(f"  警告: 頁面內容未改變 ({no_change_count}/{max_consecutive_no_change})")
                
                if no_change_count >= max_consecutive_no_change:
                    print(f"✓ 連續 {max_consecutive_no_change} 次頁面無變化，已到最後一頁，停止")
                    print(f"總共保存 {screenshot_count} 張截圖")
                    break
            else:
                no_change_count = 0  # 重置計數
            
        except Exception as e:
            print(f"✗ 點擊失敗: {e}")
            print(f"✓ 停止")
            print(f"總共保存 {screenshot_count} 張截圖")
            break

    # ---------------------
    browser.close()


with sync_playwright() as playwright:
    run(playwright)
