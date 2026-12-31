import shutil
import importlib.util

class AstraCapabilityDetector:
    def detect(self):
        commands = {
            "termux_tts": "termux-tts-speak",
            "termux_speech_to_text": "termux-speech-to-text",
            "tesseract_ocr": "tesseract"
        }
        available = {
            name: shutil.which(command) is not None
            for name, command in commands.items()
        }

        libraries = {
            "pillow": "PIL",
            "opencv": "cv2",
            "easyocr": "easyocr",
            "pytesseract": "pytesseract"
        }
        installed = {
            name: importlib.util.find_spec(module) is not None
            for name, module in libraries.items()
        }

        return {
            "voice_tools": available,
            "image_ocr_libraries": installed,
            "limitations": [
                "Tool detection does not prove camera or microphone permission.",
                "OCR availability does not mean image understanding is integrated.",
                "The current local text model does not become multimodal automatically."
            ]
        }
