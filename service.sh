#!/system/bin/sh
MODDIR=${0%/*}

until [ "$(getprop sys.boot_completed)" = "1" ]; do
    sleep 2
done

sleep 15
settings put global angle_gl_driver_all_angle 1
pm grant com.android.angle android.permission.WRITE_SECURE_SETTINGS 2>/dev/null

# Workarounds ANGLE-GL para Mali-G52 r26p0 (Redmi Note 11):
#   forceLumaWorkaroundForSameTextureCopyTexImage2D -> evita el camino lento/roto
#     de copia de planos de video (luma) => scroll mas fluido, menos flashes
#   disableTiledRendering -> sin render por tiles: mas fluidez en Mali Bifrost
# Nota: las properties de Android limitan el valor a 92 bytes — este combo entra justo
setprop debug.angle.feature_overrides_enabled forceLumaWorkaroundForSameTextureCopyTexImage2D:disableTiledRendering
