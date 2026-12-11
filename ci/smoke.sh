#!/usr/bin/env bash
# Emulator smoke test: install, launch, cycle bodies, screenshot, collect logcat. Never aborts early.
set -u
mkdir -p shots
adb install -r apk/*.apk
adb logcat -c
nohup adb logcat -v time > shots/logcat.txt 2>&1 &
adb shell am start -W -n com.thehosts.selection/.MainActivity
shot() {
  adb shell screencap -p /sdcard/shot.png && adb pull /sdcard/shot.png "shots/$1.png" || echo "screenshot $1 failed"
}
for t in 10 20 30; do sleep 10; shot "launch_${t}s"; adb devices; done
adb shell input keyevent KEYCODE_DPAD_RIGHT; sleep 10; shot next_1
adb shell input keyevent KEYCODE_DPAD_RIGHT; sleep 10; shot next_2
adb shell dumpsys meminfo com.thehosts.selection | head -40 > shots/meminfo.txt || true
adb logcat -d -b crash > shots/crash.txt || true
if adb shell pidof com.thehosts.selection; then echo "APP RUNNING"; else echo "APP NOT RUNNING"; fi
exit 0
