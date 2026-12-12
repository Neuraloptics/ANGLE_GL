# ANGLE GL para Android (arm64)

Compila ANGLE de Google con **backend GL** (GLES → GLES nativo del driver Mali/Adreno,
sin pasar por Vulkan) y lo empaqueta como APK + módulo Magisk.

**Por qué:** los ANGLE oficiales de Android usan backend Vulkan, y en GPUs viejas
(Mali Bifrost r26p0, Vulkan 1.1) los navegadores/apps hacen flashes negros cuando
aparecen videos (el driver no puede importar los buffers de video YUV a Vulkan).
El backend GL no tiene ese problema.

## Uso del APK (recomendado, sin flashear nada)

Requiere ROM userdebug o app debuggable (`ro.debuggable=1`):

```
adb install ANGLE-GL.apk
adb shell settings put global angle_debug_package com.rodri.angle.gl
```

Reiniciá las apps (o el teléfono). Todas las apps que tengan ANGLE activado
(`angle_gl_driver_all_angle=1`) pasan a usar este ANGLE-GL.

Para volver atrás:

```
adb shell settings delete global angle_debug_package
adb uninstall com.rodri.angle.gl
```

## Módulo Magisk (opcional, plan B)

`ANGLE-GL-magisk-module.zip` reemplaza el APK de ANGLE del sistema
(`/system/app/ANGLEDriver`) por la versión GL. Mismo id de módulo
(`angle_driver`), así que se flashea encima del anterior.

## Compilación

1. Andá a la pestaña **Actions**
2. Seleccioná **Build ANGLE GL (Android arm64)**
3. **Run workflow** → Run
4. Esperá ~1 hora y descargá el artefacto `angle-gl-android`

El workflow: `gclient sync` de ANGLE → `gn` con `angle_enable_gl=true,
angle_enable_vulkan=false` → `ninja` → `pack.py` (APK firmado + zip Magisk).
