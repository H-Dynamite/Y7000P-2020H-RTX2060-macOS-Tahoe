#!/usr/bin/env python3
"""Read-only checks for the stock repository. Python 3.9+, standard library only."""
import hashlib
import plistlib
import re
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
EFI = ROOT / "EFI"


def require(ok, label):
    if not ok:
        raise ValueError(label)


def file_refs(c):
    yield "BOOT/BOOTx64.efi"
    yield "OC/OpenCore.efi"
    yield "OC/config.plist"
    for area, key, folder in (("ACPI", "Add", "ACPI"), ("UEFI", "Drivers", "Drivers"),
                              ("Misc", "Tools", "Tools"), ("Kernel", "Add", "Kexts")):
        for item in c[area][key]:
            if not item["Enabled"]:
                continue
            if area == "Kernel":
                for field in ("PlistPath", "ExecutablePath"):
                    if item[field]:
                        yield f"OC/Kexts/{item['BundlePath']}/{item[field]}"
            else:
                yield f"OC/{folder}/{item['Path']}"


def validate():
    manifest = {}
    for line in (ROOT / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        rel = PurePosixPath(name)
        require(name.startswith(("EFI/", "tools/", "patches/")) and
                ".." not in rel.parts and "\\" not in name and ":" not in name,
                "Unexpected manifest entry")
        require(re.fullmatch("[0-9a-f]{64}", digest) and name not in manifest, "Invalid manifest")
        p = ROOT / rel
        require(ROOT in p.resolve().parents and p.is_file(), f"Missing file: {name}")
        require(hashlib.sha256(p.read_bytes()).hexdigest() == digest, f"Changed file: {name}")
        manifest[name] = digest
    entries = {}
    for p in EFI.rglob("*"):
        if p.is_file():
            name = p.relative_to(EFI).as_posix()
            if p.name == ".DS_Store" or p.name.startswith("._"):
                continue
            require("EFI/" + name in manifest, f"Unexpected file: {name}")
            require(name.casefold() not in entries, f"Case collision: {name}")
            entries[name.casefold()] = p
    require({"tools/test_first_hdmi.py", "tools/verify.py", "patches/first-hdmi.patch"} <= set(manifest),
            "Incomplete manifest")
    cfg = plistlib.loads((EFI / "OC/config.plist").read_bytes())
    generic = cfg["PlatformInfo"]["Generic"]
    for field in ("SystemSerialNumber", "SystemUUID", "MLB", "ROM"):
        require(not generic[field], "Personal identity value in " + field)
    args = cfg["NVRAM"]["Add"]["7C436110-AB2A-4BBB-A880-FE41995C9F82"]["boot-args"].split()
    for arg in ("nvfb=1", "gfxrst=4", "nvfbfirst=0x400"):
        require(args.count(arg) == 1, "Unexpected argument count for " + arg)
    require(not any(k["Enabled"] and "nvrmfb" in k["BundlePath"].lower()
                    for k in cfg["Kernel"]["Add"]), "Unexpected NVRMFB injection")
    refs = list(file_refs(cfg))
    for name in refs:
        p = entries.get(name.replace("\\", "/").casefold())
        require(p and p.stat().st_size, f"Missing reference: {name}")
        if p.suffix.lower() == ".plist":
            plistlib.loads(p.read_bytes())
        if p.suffix.lower() == ".efi":
            data = p.read_bytes()
            ofs = int.from_bytes(data[60:64], "little")
            require(data[:2] == b"MZ" and data[ofs:ofs+6] == b"PE\0\0\x64\x86",
                    f"Unexpected EFI architecture: {name}")
    print(f"PASS: {len(entries)} EFI files, {len(refs)} boot and enabled references, "
          f"{len(manifest)} SHA-256 checks. No boot or driver loading attempted.")


if __name__ == "__main__":
    try:
        validate()
    except (OSError, ValueError, KeyError, plistlib.InvalidFileException) as exc:
        print("FAIL:", exc, file=sys.stderr)
        sys.exit(1)
