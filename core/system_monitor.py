import os
import shutil
import platform
from pathlib import Path

class AstraSystemMonitor:
    def status(self):
        result = {
            "platform": platform.platform(),
            "architecture": platform.machine(),
            "python": platform.python_version(),
            "cpu_count": os.cpu_count(),
            "ram": {},
            "storage": {},
            "status": "available"
        }

        try:
            values = {}
            for line in Path("/proc/meminfo").read_text().splitlines():
                key, value = line.split(":", 1)
                values[key] = int(value.strip().split()[0]) * 1024
            total = values.get("MemTotal", 0)
            available = values.get("MemAvailable", values.get("MemFree", 0))
            result["ram"] = {
                "total_mb": round(total / 1048576, 1),
                "available_mb": round(available / 1048576, 1),
                "used_mb": round((total - available) / 1048576, 1)
            }
        except Exception as exc:
            result["ram"] = {"error": str(exc)}

        try:
            usage = shutil.disk_usage(Path.home())
            result["storage"] = {
                "total_gb": round(usage.total / 1073741824, 2),
                "used_gb": round(usage.used / 1073741824, 2),
                "free_gb": round(usage.free / 1073741824, 2)
            }
        except Exception as exc:
            result["storage"] = {"error": str(exc)}

        return result
