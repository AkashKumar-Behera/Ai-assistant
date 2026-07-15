# actions/play_music.py
import time
import subprocess
import os
import platform
import requests

def play_cloud_music(parameters=None, player=None) -> str:
    params = parameters or {}
    action = params.get("action", "").lower().strip()
    song_name = params.get("song_name", "").strip()

    system = platform.system()
    if system != "Windows":
        return f"Music automation is only supported on Windows. Current OS: {system}"

    app_path = r"A:\Development\CloudBeatz\build\windows\x64\runner\Release\CloudBeatz.exe"
    base_url = "http://127.0.0.1:8082"

    def send_cmd(endpoint, query_params=None, timeout=2.0):
        try:
            r = requests.get(f"{base_url}{endpoint}", params=query_params, timeout=timeout)
            if r.status_code == 200:
                return r.json()
        except requests.exceptions.RequestException:
            pass
        return None

    # Check if app is running and API is active
    status = send_cmd("/status")
    if not status:
        # Launch it
        if os.path.exists(app_path):
            try:
                subprocess.Popen([app_path])
                print("[play_music] 🚀 CloudBeatz launched in background.")
                # Wait for local server to spin up (max 5 seconds)
                for _ in range(10):
                    time.sleep(0.5)
                    status = send_cmd("/status")
                    if status:
                        break
            except Exception as e:
                return f"Failed to launch CloudBeatz: {e}"
        else:
            return f"CloudBeatz executable not found at: {app_path}"

    if not send_cmd("/status"):
        return "Could not connect to CloudBeatz Local API, sir."

    # Bring CloudBeatz to foreground/focus
    try:
        import pygetwindow as gw
        windows = gw.getWindowsWithTitle("CloudBeatz")
        if windows:
            win = windows[0]
            if win.isMinimized:
                win.restore()
            win.activate()
            time.sleep(0.1)
    except Exception as e:
        print(f"[play_music] Error focusing window: {e}")

    # Handle volume control
    if action == "volume":
        val = params.get("volume_level") if params.get("volume_level") is not None else song_name
        if val:
            try:
                val_str = str(val).replace("%", "").strip()
                level_val = float(val_str)
                if level_val > 1.0:
                    level = level_val / 100.0
                else:
                    level = level_val
                
                from core.audio_control import set_app_volume
                set_app_volume(level)
                return f"Set CloudBeatz volume to {int(level * 100)}% using Windows Volume Mixer, sir."
            except Exception as e:
                return f"Failed to set volume: {e}"
        return "Please specify a volume level, sir."

    # Handle media playback controls
    if action in ["play", "pause", "next", "prev", "skip", "previous", "back"] and not song_name:
        act = "play" if action == "play" else ("pause" if action == "pause" else ("next" if action in ["next", "skip"] else "prev"))
        res = send_cmd(f"/{act}")
        if res:
            return f"Performed {action} action on CloudBeatz via Local API, sir."
        return f"Failed to perform playback control {action} via API."

    # Search and play a song
    if not song_name:
        return "Please specify a song name, sir."

    print(f"[play_music] 🎵 Sending search & play API request for: '{song_name}'")
    res = send_cmd("/search_play", {"query": song_name}, timeout=10.0)
    if res and res.get("result") == "success":
        return f"Playing '{res.get('title')}' by {res.get('artist')} on CloudBeatz, sir."
    elif res:
        return f"Could not find or play song: {res.get('message')}"
    return "Failed to communicate with CloudBeatz Local API."
