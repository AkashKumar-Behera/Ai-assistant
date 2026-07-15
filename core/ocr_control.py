# core/ocr_control.py
import subprocess
import json
import pyautogui
import time
import platform

def get_screen_words():
    if platform.system() != "Windows":
        return []

    # PowerShell script to capture screen and run native Windows OCR
    ps_script = """
    [void][System.Reflection.Assembly]::LoadWithPartialName("System.Drawing")
    [void][System.Reflection.Assembly]::LoadWithPartialName("System.Windows.Forms")
    
    # Capture Screen
    $bounds = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
    $bmp = New-Object System.Drawing.Bitmap $bounds.Width, $bounds.Height
    $graphics = [System.Drawing.Graphics]::FromImage($bmp)
    $graphics.CopyFromScreen($bounds.Location, [System.Drawing.Point]::Empty, $bounds.Size)
    $tempPath = [System.IO.Path]::Combine([System.IO.Path]::GetTempPath(), "screen_ocr.png")
    $bmp.Save($tempPath, [System.Drawing.Imaging.ImageFormat]::Png)
    $graphics.Dispose()
    $bmp.Dispose()

    # OCR using WinRT
    [void][Windows.Security.Cryptography.CryptographicBuffer, Windows.Security.Cryptography, ContentType=WindowsRuntime]
    [void][Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Storage.Streams, ContentType=WindowsRuntime]
    [void][Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType=WindowsRuntime]
    [void][Windows.Media.Ocr.OcrEngine, Windows.Media.Ocr, ContentType=WindowsRuntime]

    $file = [Windows.Storage.StorageFile]::GetFileFromPathAsync($tempPath).GetResults()
    $stream = $file.OpenAsync([Windows.Storage.FileAccessMode]::Read).GetResults()
    $decoder = [Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream).GetResults()
    $bitmap = $decoder.GetSoftwareBitmapAsync().GetResults()

    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
    $result = $engine.RecognizeAsync($bitmap).GetResults()

    $output = @()
    foreach ($line in $result.Lines) {
        foreach ($word in $line.Words) {
            $output += @{
                Text = $word.Text
                X = $word.BoundingRect.X
                Y = $word.BoundingRect.Y
                Width = $word.BoundingRect.Width
                Height = $word.BoundingRect.Height
            }
        }
    }
    Remove-Item $tempPath -Force -ErrorAction SilentlyContinue
    Write-Output (ConvertTo-Json $output)
    """
    try:
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        
        proc = subprocess.Popen(
            ["powershell", "-NoProfile", "-Command", ps_script],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            startupinfo=startupinfo
        )
        stdout, stderr = proc.communicate()
        if proc.returncode == 0 and stdout.strip():
            return json.loads(stdout)
        else:
            print("[OCR] Script Error or empty stdout:", stderr)
            return []
    except Exception as e:
        print("[OCR] Exception:", e)
        return []

def click_on_text(text_query: str) -> bool:
    query_words = text_query.lower().split()
    if not query_words:
        return False
        
    print(f"[OCR] Scanning screen for text: '{text_query}'")
    words = get_screen_words()
    if not words:
        print("[OCR] No words detected on screen.")
        return False
        
    # We want to find a contiguous sequence of words that match query_words
    for i in range(len(words) - len(query_words) + 1):
        match = True
        for j in range(len(query_words)):
            w = words[i + j]
            # Match query word as substring
            if query_words[j] not in w['Text'].lower():
                match = False
                break
            # Check if they are roughly on the same line/level
            if j > 0:
                prev = words[i + j - 1]
                # Y difference should be small, and X difference should be reasonable
                if abs(w['Y'] - prev['Y']) > 18 or (w['X'] - (prev['X'] + prev['Width'])) > 100:
                    match = False
                    break
        if match:
            first_word = words[i]
            last_word = words[i + len(query_words) - 1]
            
            click_x = first_word['X'] + int((last_word['X'] + last_word['Width'] - first_word['X']) / 2)
            click_y = first_word['Y'] + int(first_word['Height'] / 2)
            
            print(f"[OCR] Found text match! Clicking at ({click_x}, {click_y})")
            
            # Save current mouse position, click, and restore
            orig_x, orig_y = pyautogui.position()
            pyautogui.click(click_x, click_y)
            pyautogui.moveTo(orig_x, orig_y)
            return True
            
    print(f"[OCR] Text '{text_query}' not found on screen.")
    return False
