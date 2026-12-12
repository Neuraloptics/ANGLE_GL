# ANGLE-GL para Android (arm64)

Compila ANGLE de Google con **backend GL** (GLES → GLES nativo del driver, sin pasar
por Vulkan) y lo empaqueta como APK de driver de sistema + módulo Magisk.

Probado en el mundo real: **Redmi Note 11 (selene) · Helio G85 · Mali-G52 MC2 (Bifrost r26p0)
· PixelOS Android 14 (root Magisk)** — funciona a nivel de sistema con
`angle_gl_driver_all_angle=1`: apps Chromium, HWUI de todas las apps y juegos cargan,
renderizan y no se cuelgan.

## ⚠️ El descubrimiento clave (leé esto si vas a compilar)

Un ANGLE standalone compilado con GN args por defecto **carga pero congela las apps**
(los procesos Chromium quedan en deadlock en el splash). La causa es la ABI inestable
de libc++: los `std::string` que ANGLE intercambia con el loader de Android se corrompen.

**El fix es obligatorio:**

```gn
libcxx_abi_unstable = false
```

Args completos usados y verificados en un Mali-G52 r26p0:

```gn
target_os = "android"
target_cpu = "arm64"
angle_enable_vulkan = false
angle_enable_gl = true
angle_enable_null = false
angle_enable_swiftshader = false
angle_enable_hlsl = false
angle_build_all = false
angle_has_histograms = false
angle_has_rapidjson = false
libcxx_abi_unstable = false
dcheck_always_on = false
angle_libs_suffix = "_angle"
treat_warnings_as_errors = false
symbol_level = 0
```

(El fork de PojavLauncher ya sabía esto — "libcxx_abi_unstable ... ya que rompe
std::string" — pero no está documentado en ningún lado para builds de driver de sistema.)

## Contenido

| Archivo | Qué es |
|---|---|
| `ANGLE-GL.apk` | Driver ANGLE-GL empaquetado como APK de sistema (`com.android.angle`, responde al intent `android.app.action.ANGLE_FOR_ANDROID`) |
| `ANGLE-GL-magisk-module.zip` | Módulo Magisk: instala el APK en `/system/app/ANGLEDriver` + `service.sh` + `system.prop` con `angle_gl_driver_all_angle=1` |

## Uso del módulo Magisk

1. Flasheá `ANGLE-GL-magisk-module.zip` desde la app de Magisk
2. Reboot
3. El módulo activa ANGLE-GL global (`all_angle=1`). Si ya tenías otro módulo de
   ANGLE (por ejemplo el de Vulkan), este lo reemplaza en el mismo path
   (`/data/adb/modules/angle_driver`)

Para volver atrás: desinstalá el módulo desde Magisk (o borrá
`/data/adb/modules/angle_driver`) y reboot.

## Límite conocido (drivers Mali Bifrost viejos)

Los flashes negros al hacer scroll en feeds con videos (x.com, etc.) **no los arregla
ningún backend de ANGLE** (ni GL ni Vulkan): es una limitación del import de buffers
de video AHB de MediaCodec en el driver Mali r26p0, tanto por el camino GL como por
el Vulkan. Sin ANGLE (driver nativo) los flashes no ocurren. Si te molestan, usá el
modo lista (`all_angle=0` + `angle_gl_driver_selection_pkgs`) para dejar los navegadores
en native y tener ANGLE en el resto.

## Compilación

1. Andá a la pestaña **Actions**
2. Seleccioná **Build ANGLE GL (Android arm64)**
3. **Run workflow** → Run
4. Bajá los artefactos de la run terminada

El workflow compila ANGLE (checkout completo de google/angle + NDK), aplica los args
de arriba, empaqueta el APK con aapt2/zipalign/apksigner y genera el zip de Magisk.

## Estructura del repo

- `.github/workflows/build-angle.yml` — CI que compila y empaqueta todo
- `AndroidManifest.xml` — manifiesto del APK (paquete `com.android.angle`, v101)
- `service.sh` / `system.prop` — lógica y props del módulo Magisk
- `pack.py` — empaquetador del APK (libs guardadas sin comprimir, alineado, firmado)

## Créditos

- Diagnóstico, dispositivo de prueba y testing de campo: **Rodri** 🐋
- Basado en el hallazgo de ABI del fork [PojavLauncherTeam/angle](https://github.com/PojavLauncherTeam/angle)
- ANGLE es un proyecto de Google: [google/angle](https://github.com/google/angle)
