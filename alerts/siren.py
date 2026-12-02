import platform
import threading
import time

class Siren:
    def __init__(self):
        self._lock = threading.Lock()
        self._running = False

    def play(self):
        with self._lock:
            if self._running:
                return
            self._running = True

        threading.Thread(target=self._play_sound, daemon=True, name="surveillance-siren").start()

    def _play_sound(self):
        try:
            print("🚨 SIREN: critical event detected", flush=True)
            if platform.system() == "Windows":
                import winsound
                winsound.MessageBeep(winsound.MB_ICONHAND)
                winsound.PlaySound("SystemHand", winsound.SND_ALIAS)
                for _ in range(4):
                    winsound.Beep(1200, 350)
                    winsound.Beep(800, 350)
                    time.sleep(0.05)
            else:
                for _ in range(6):
                    print("\a", end="", flush=True)
                    time.sleep(0.25)
        except Exception as exc:
            print(f"Siren error: {exc}", flush=True)
        finally:
            with self._lock:
                self._running = False
