"""User-supplied screenshot observer; does not capture the device screen."""
from pathlib import Path
import shutil
import subprocess

def analyze_screenshot(image_path):
    path = Path(image_path).expanduser()
    if not path.is_file():
        return {"status": "error", "message": "Screenshot file not found."}
    result = {
        "status": "ok", "file": str(path),
        "size_bytes": path.stat().st_size,
        "capture_mode": "user-supplied screenshot",
        "text": "",
        "message": "No continuous screen capture is performed."
    }
    tesseract = shutil.which("tesseract")
    if tesseract:
        proc = subprocess.run([tesseract, str(path), "stdout"],
                              capture_output=True, text=True, timeout=30)
        if proc.returncode == 0:
            result["text"] = proc.stdout.strip()
    else:
        result["message"] += " Install tesseract for local OCR, or provide a written observation."
    return result
