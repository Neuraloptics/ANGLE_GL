#!/system/bin/sh
MODDIR=${0%/*}

until [ "$(getprop sys.boot_completed)" = "1" ]; do
    sleep 2
done

sleep 15
settings put global angle_gl_driver_all_angle 1
pm grant com.android.angle android.permission.WRITE_SECURE_SETTINGS 2>/dev/null
