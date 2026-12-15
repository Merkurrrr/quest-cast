"""Generate NSIS commands that remove only files shipped with the installer."""
from pathlib import Path

packaging = Path(__file__).resolve().parent
root = packaging / "stage" / "windows"
paths = list(root.rglob("*"))

def nsis_path(path):
    return str(path.relative_to(root)).replace("/", "\\")

lines = [f'  Delete "$INSTDIR\\{nsis_path(p)}"' for p in paths if p.is_file()]
lines.extend(f'  RMDir "$INSTDIR\\{nsis_path(p)}"' for p in sorted(paths, key=lambda p: len(p.parts), reverse=True) if p.is_dir())
(packaging / "stage" / "uninstall.nsh").write_text("\n".join(lines)+"\n")
