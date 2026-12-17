set -eu
out=android/app/build/outputs/apk/debug
adb install -g "$out/app-debug.apk"
adb shell am start -W -n app.lume.lab/app.lume.mobile.Main
screen(){
  adb shell uiautomator dump /sdcard/window.xml >/dev/null
  adb exec-out cat /sdcard/window.xml > "$RUNNER_TEMP/window.xml"
  grep -q 'Brasa' "$RUNNER_TEMP/window.xml"
}
for i in $(seq 1 16); do
  if screen; then break; fi
  sleep 3
done
screen || { grep -oE 'text="[^"]{0,120}"' "$RUNNER_TEMP/window.xml" | head -20; exit 1; }
echo "Interface Brasa carregada"
adb shell input keyevent KEYCODE_HOME
sleep 6
adb shell dumpsys activity services app.lume.lab | grep -q 'isForeground=true'
echo "Foreground service OK"
adb shell am start -W -n app.lume.lab/app.lume.mobile.Main
sleep 3
screen
echo "Retorno OK"
for i in $(seq 1 36); do
  log=$(adb logcat -d -s LumeTest:I)
  if echo "$log" | grep -Eq 'CATALOG_OK|ENGINE_FAIL'; then break; fi
  sleep 2
done
echo "$log"
echo "$log" | grep -q ENGINE_OK
echo "$log" | grep -q CATALOG_OK
