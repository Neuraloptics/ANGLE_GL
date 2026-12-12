#!/usr/bin/env python3
"""Empaqueta las librerias ANGLE-GL en un APK firmado y un modulo Magisk."""
import glob
import os
import shutil
import subprocess
import sys
import zipfile

ANDROID_HOME = os.environ.get("ANDROID_HOME", "/usr/local/lib/android/sdk")
LIBS = ["libEGL_angle.so", "libGLESv2_angle.so", "libGLESv1_CM_angle.so"]
SRC = "angle/out/Android"
DIST = "dist"
MODULE_DIR = "module_build"


def newest(pattern):
    hits = sorted(glob.glob(pattern))
    if not hits:
        sys.exit(f"ERROR: no se encontro {pattern}")
    return hits[-1]


def run(cmd, **kw):
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True, **kw)


def main():
    os.makedirs(DIST, exist_ok=True)

    build_tools = newest(os.path.join(ANDROID_HOME, "build-tools", "*"))
    aapt = os.path.join(build_tools, "aapt")
    zipalign = os.path.join(build_tools, "zipalign")
    apksigner = os.path.join(build_tools, "apksigner")
    android_jar = newest(os.path.join(ANDROID_HOME, "platforms", "*", "android.jar"))

    # Verificar que las .so existan y tengan el backend GL
    for lib in LIBS:
        p = os.path.join(SRC, lib)
        if not os.path.exists(p):
            sys.exit(f"ERROR: falta {p}")
        data = open(p, "rb").read()
        gl_ok = b"libEGL.so" in data
        vk = b"libvulkan.so" in data
        print(f"{lib}: {len(data)} bytes | backend GL: {gl_ok} | refs vulkan: {vk}")

    # Keystore efimero para firmar
    subprocess.run(
        ["keytool", "-genkeypair", "-keystore", "debug.keystore",
         "-storepass", "android", "-keypass", "android", "-alias", "anglegl",
         "-dname", "CN=ANGLE GL", "-keyalg", "RSA", "-keysize", "2048",
         "-validity", "10000"],
        check=True,
    )

    # 1) APK base solo con el manifest
    run([aapt, "package", "-f", "-M", "AndroidManifest.xml",
         "-I", android_jar, "-F", "build/angle-unsigned.apk"])

    # 2) Agregar las .so
    os.makedirs("build/lib/arm64-v8a", exist_ok=True)
    for lib in LIBS:
        shutil.copy(os.path.join(SRC, lib), f"build/lib/arm64-v8a/{lib}")
    for lib in LIBS:
        run([aapt, "add", "build/angle-unsigned.apk", f"lib/arm64-v8a/{lib}"],
            cwd="build")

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


if __name__ == "__main__":
    main()
