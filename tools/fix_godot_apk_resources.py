"""Restore the compiled Android themed-icon resource discarded by Godot 4.7.2."""
import sys
from zipfile import ZipFile, ZIP_DEFLATED

icon = "res/mipmap-anydpi-v26/icon.xml"
themed = "res/mipmap-anydpi-v26/themed_icon.xml"
with ZipFile(sys.argv[1], "a", compression=ZIP_DEFLATED) as apk:
    if themed not in apk.namelist():
        if icon not in apk.namelist():
            raise ValueError(f"Export lacks Android's compiled icon XML: {icon}")
        apk.writestr(themed, apk.read(icon))
