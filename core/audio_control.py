# core/audio_control.py
import time
import platform
import requests

_TARGET_APPS = ["chromebeatz.exe", "cloudbeatz.exe", "chrome.exe", "brave.exe", "spotify.exe"]
_original_volumes = {}

def set_app_volume(volume_level: float):
    if platform.system() != "Windows":
        return

    # First attempt to set CloudBeatz volume directly via local REST API
    api_success = False
    try:
        cloudbeatz_vol = volume_level
        if volume_level >= 1.0:
            cloudbeatz_vol = _original_volumes.get("cloudbeatz_api", 1.0)
            
        r = requests.get(f"http://127.0.0.1:8082/volume", params={"level": cloudbeatz_vol}, timeout=0.5)
        if r.status_code == 200:
            print(f"[AudioControl] Set CloudBeatz volume via REST API to {cloudbeatz_vol:.2f}")
            api_success = True
    except Exception:
        pass

    try:
        from pycaw.pycaw import AudioUtilities, ISimpleAudioVolume
        sessions = AudioUtilities.GetAllSessions()
        for session in sessions:
            if session.Process:
                try:
                    proc_name = session.Process.name().lower()
                except Exception:
                    continue

                    
                if any(target in proc_name for target in _TARGET_APPS):
                    try:
                        volume = session._ctl.QueryInterface(ISimpleAudioVolume)
                        if proc_name not in _original_volumes:
                            _original_volumes[proc_name] = volume.GetMasterVolume()
                        
                        target_vol = volume_level
                        if volume_level >= 1.0 and proc_name in _original_volumes:
                            target_vol = _original_volumes[proc_name]
                        
                        volume.SetMasterVolume(target_vol, None)
                        print(f"[AudioControl] Set {proc_name} volume to {target_vol:.2f}")
                    except Exception as ex:
                        print(f"[AudioControl] Error setting volume for {proc_name}: {ex}")
    except Exception as e:
        print(f"[AudioControl] PyCaw error: {e}")

def duck_media_volume(level: float = 0.30):
    print(f"[AudioControl] 🔇 Ducking media volume to {level:.2f}")
    try:
        r = requests.get("http://127.0.0.1:8082/status", timeout=0.5)
        if r.status_code == 200:
            status_data = r.json()
            _original_volumes["cloudbeatz_api"] = status_data.get("volume", 1.0)
    except Exception:
        pass

    set_app_volume(level)

def restore_media_volume():
    print("[AudioControl] 🔊 Restoring media volume to original levels")
    set_app_volume(1.0)

def is_music_playing() -> bool:
    try:
        r = requests.get("http://127.0.0.1:8082/status", timeout=0.5)
        if r.status_code == 200:
            status_data = r.json()
            if status_data.get("status") == "playing":
                return True
    except Exception:
        pass

    if platform.system() != "Windows":
        return False
    try:
        from pycaw.pycaw import AudioUtilities
        sessions = AudioUtilities.GetAllSessions()
        for session in sessions:
            if session.Process:
                try:
                    proc_name = session.Process.name().lower()
                except Exception:
                    continue
                if any(target in proc_name for target in _TARGET_APPS):
                    try:
                        if session.State == 1:
                            return True
                    except Exception:
                        pass
    except Exception:
        pass
    return False
