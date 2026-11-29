"""Assert the requested ABI and 16 KiB p_align on every ELF PT_LOAD."""
import struct
import sys
import zipfile

abi = sys.argv[2] if len(sys.argv) > 2 else "arm64-v8a"
machine, machine_name = {"arm64-v8a": (183, "AArch64"), "x86_64": (62, "x86-64")}[abi]

with zipfile.ZipFile(sys.argv[1]) as apk:
    libs = [name for name in apk.namelist() if name.startswith("lib/") and name.endswith(".so")]
    assert libs and {name.split("/")[1] for name in libs} == {abi}, libs
    for name in libs:
        data = apk.read(name)
        assert data[:6] == b"\x7fELF\x02\x01", name
        assert struct.unpack_from("<H", data, 18)[0] == machine, name
        offset = struct.unpack_from("<Q", data, 32)[0]
        stride, count = struct.unpack_from("<HH", data, 54)
        aligns = []
        for i in range(count):
            kind, _, file_pos, virtual, _, _, _, align = struct.unpack_from("<IIQQQQQQ", data, offset+i*stride)
            if kind == 1:
                assert align >= 16384 and file_pos % 16384 == virtual % 16384, (name, align)
                aligns.append(hex(align))
        assert aligns, name
        print(name, f"ELF {machine_name} PT_LOAD alignments:", ", ".join(aligns))
