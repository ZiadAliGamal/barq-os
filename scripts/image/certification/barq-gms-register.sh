#!/system/bin/sh
# Barq OS: first-boot helper for Google Play Protect registration.
#
# When the device is not recognized as certified even with the spoofed fingerprint (for example, when Google bans it),
# the person can register the device's GSF ID at google.com/android/uncertified. This script runs once on the first
# boot after the person signs in to a Google account, finds the GSF ID and saves it. Settings > About > Android
# version shows it, and the person can open the registration page from there if needed.
#
# After registration, the person restarts the device: Google's servers will then accept it as certified.
# The script does not run again once the GSF ID has been saved.

MARKER="/data/misc/barq/.gms_registered"
LOG_TAG="BarqGmsRegister"

log() { /system/bin/log -t "$LOG_TAG" "$1"; }

# Already done.
if [ -f "$MARKER" ]; then
    exit 0
fi

# Wait for the system to be ready and for microG to have done its first check-in.
sleep 60

# The GSF ID (Google Services Framework ID) is in microG's checkin database.
CHECKIN_DB="/data/data/com.google.android.gms/databases/checkin.db"
if [ ! -f "$CHECKIN_DB" ]; then
    log "No checkin database yet — microG has not registered."
    exit 0
fi

# The android_id from the checkin is the GSF ID, as a decimal number.
GSF_ID=$(sqlite3 "$CHECKIN_DB" "SELECT value FROM main WHERE name='android_id';" 2>/dev/null)
if [ -z "$GSF_ID" ] || [ "$GSF_ID" = "0" ]; then
    log "No GSF ID in the checkin database."
    exit 0
fi

# Convert to hexadecimal, which is what the registration page expects.
GSF_HEX=$(printf '%x' "$GSF_ID" 2>/dev/null)
if [ -z "$GSF_HEX" ]; then
    log "Could not convert GSF ID."
    exit 0
fi

log "GSF ID: $GSF_ID (hex: $GSF_HEX)"

# Save the GSF ID where the Settings app and the person can find it.
mkdir -p /data/misc/barq
echo "$GSF_HEX" > /data/misc/barq/gsf_id
chmod 644 /data/misc/barq/gsf_id

# Set a system property so that Settings > About can show the GSF ID and registration link.
setprop ro.barq.gsf_id "$GSF_HEX"

log "GSF ID saved: $GSF_HEX"

# Mark as done so we don't run again.
echo "$GSF_HEX" > "$MARKER"
chmod 644 "$MARKER"
