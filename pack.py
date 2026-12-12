#!/usr/bin/env python3
"""Empaqueta las librerias ANGLE-GL en un APK firmado y un modulo Magisk."""
import glob
import os
import re
import shutil
import subprocess
import sys
import zipfile

ANDROID_HOME = os.environ.get("ANDROID_HOME", "/usr/local/lib/android/sdk")
LIBS = ["libEGL_angle.so", "libGLESv2_angle.so", "libGLESv1_CM_angle.so"]
SRC = "angle/out/Android"
DIST = "dist"
MODULE_DIR = "module_build"


def version_key(path):
    m = re.findall(r"\d+", os.path.basename(path))
    return [int(x) for x in m] or [0]


def newest(pattern):
    hits = sorted(glob.glob(pattern), key=version_key)
    if not hits:
        sys.exit(f"ERROR: no se encontro {pattern} (ANDROID_HOME={ANDROID_HOME})")
    return hits[-1]


def run(cmd, **kw):
    print("+", " ".join(cmd))
    p = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if p.stdout:
        print(p.stdout[-3000:])
    if p.returncode != 0:
        print(p.stderr[-5000:])
        sys.exit(f"ERROR: fallo {cmd[0]} (exit {p.returncode})")
    return p


def main():
    print("ANDROID_HOME =", ANDROID_HOME)
    print("build-tools:", os.listdir(os.path.join(ANDROID_HOME, "build-tools")) or "VACIO")
    print("platforms:", os.listdir(os.path.join(ANDROID_HOME, "platforms")) or "VACIO")
    os.makedirs(DIST, exist_ok=True)

    build_tools = newest(os.path.join(ANDROID_HOME, "build-tools", "*"))
    aapt2 = os.path.join(build_tools, "aapt2")
    zipalign = os.path.join(build_tools, "zipalign")
    apksigner = os.path.join(build_tools, "apksigner")
    android_jar = newest(os.path.join(ANDROID_HOME, "platforms", "*", "android.jar"))
    print("usando build-tools:", build_tools)
    print("usando android.jar:", android_jar)

    # Verificar que las .so existan y reportar backend
    os.makedirs("build/lib/arm64-v8a", exist_ok=True)
    for lib in LIBS:
        p = os.path.join(SRC, lib)
        if not os.path.exists(p):
            print("contenido de", SRC, ":", os.listdir(SRC) if os.path.isdir(SRC) else "NO EXISTE")
            sys.exit(f"ERROR: falta {p}")
        shutil.copy(p, f"build/lib/arm64-v8a/{lib}")
        data = open(p, "rb").read()
        print(f"{lib}: {len(data)} bytes | carga libEGL nativo: {b'libEGL.so' in data} | refs vulkan: {b'libvulkan.so' in data}")

    # Keystore efimero para firmar
    subprocess.run(
        ["keytool", "-genkeypair", "-keystore", "debug.keystore",
         "-storepass", "android", "-keypass", "android", "-alias", "anglegl",
         "-dname", "CN=ANGLE GL", "-keyalg", "RSA", "-keysize", "2048",
         "-validity", "10000"],
        check=True, capture_output=True,
    )

    # 1) APK base solo con el manifest (aapt2 link)
    run([aapt2, "link", "-I", android_jar, "--manifest", "AndroidManifest.xml",
         "-o", "build/angle-unsigned.apk"])

    # 2) Agregar las .so con python (zipfile)
    with zipfile.ZipFile("build/angle-unsigned.apk", "a", zipfile.ZIP_DEFLATED) as z:
        for lib in LIBS:
            z.write(f"build/lib/arm64-v8a/{lib}", f"lib/arm64-v8a/{lib}")

    # 3) Alinear y firmar
    run([zipalign, "-f", "4", "build/angle-unsigned.apk", "build/angle-aligned.apk"])
    run([apksigner, "sign", "--ks", "debug.keystore",
         "--ks-pass", "pass:android", "--key-pass", "pass:android",
         "--out", f"{DIST}/ANGLE-GL.apk", "build/angle-aligned.apk"])

    # 4) Modulo Magisk (misma estructura que el modulo original)
    os.makedirs(f"{MODULE_DIR}/system/app/ANGLEDriver", exist_ok=True)
    shutil.copy(f"{DIST}/ANGLE-GL.apk",
                f"{MODULE_DIR}/system/app/ANGLEDriver/ANGLEDriver.apk")
    with open(f"{MODULE_DIR}/module.prop", "w") as f:
        f.write("id=angle_driver\n"
                "name=ANGLE Driver (GL backend)\n"
                "version=v2.0-gl\n"
                "versionCode=2\n"
                "author=Rodri\n"
                "description=ANGLE GLES->GLES nativo (backend GL) para uso global\n")
    for f in ("service.sh", "system.prop"):
        if os.path.exists(f):
            shutil.copy(f, f"{MODULE_DIR}/{f}")

    module_zip = f"{DIST}/ANGLE-GL-magisk-module.zip"
    if os.path.exists(module_zip):
        os.remove(module_zip)
    with zipfile.ZipFile(module_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(MODULE_DIR):
            for fn in files:
                full = os.path.join(root, fn)
                arc = os.path.relpath(full, MODULE_DIR)
                z.write(full, arc)

    print("OK:", f"{DIST}/ANGLE-GL.apk", "y", module_zip)
    for root, _, files in os.walk(DIST):
        for fn in files:
            full = os.path.join(root, fn)
            print("  artifact:", full, os.path.getsize(full), "bytes")


if __name__ == "__main__":
    main()
