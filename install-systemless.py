#!/usr/bin/env python3
"""Install a Phonesky-only Magisk module and expose it for a framework restart."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shlex
import subprocess

BASE = Path(__file__).resolve().parent
ADB = ['/opt/android-sdk/platform-tools/adb', '-s', '170221205620116']
REMOTE = '/data/adb/modules/m10_phonesky'
LIVE = '/debug_ramdisk/m10-phonesky-live'
manifest = json.loads((BASE / 'module-manifest.json').read_text())


def shell(command, timeout=45):
    return subprocess.check_output(ADB + ['shell', command], text=True, timeout=timeout).strip()


assert shell('getprop ro.boot.serialno') == '170221205620116'
assert shell('getprop sys.boot_completed') == '1'
assert shell('getenforce') == 'Enforcing'
assert '31.1' in shell('magisk -v')
assert 'u:r:magisk:s0' in shell('su -c id')
assert not (BASE / 'systemless-install.json').exists()
assert shell(f'test ! -e {REMOTE}; echo $?') == '0'
assert shell(f'test ! -e {LIVE}; echo $?') == '0'
original_mounts = shell('cat /proc/1/mountinfo')
(BASE / 'mountinfo-before-systemless.txt').write_text(original_mounts + '\n')
snapshot = shell('ls -laZ /system/priv-app /system/etc/permissions; '
                 'sha256sum /system/etc/permissions/*; '
                 'stat -c "%i" /data/user/0/com.google.android.gms; '
                 'dumpsys package com.google.android.gms | grep -E "versionName|versionCode|User 0:"')
(BASE / 'systemless-before.txt').write_text(snapshot + '\n')
for path, facts in manifest['files'].items():
    data = (BASE / 'm10_phonesky' / path).read_bytes()
    assert len(data) == facts['bytes'] and hashlib.sha256(data).hexdigest() == facts['sha256']
subprocess.run(ADB + ['push', str(BASE / 'm10_phonesky'), REMOTE], check=True, timeout=120)
lines = shell(rf'find {REMOTE} -type f -exec sha256sum {{}} \;').splitlines()
device_hashes = {line.split(None, 1)[1].removeprefix(REMOTE + '/'): line.split()[0] for line in lines}
assert device_hashes == {path: facts['sha256'] for path, facts in manifest['files'].items()}

command = rf'''set -e
chown -R 0:0 {REMOTE}
find {REMOTE} -type d -exec chmod 0755 {{}} \;
find {REMOTE} -type f -exec chmod 0644 {{}} \;
chcon -R u:object_r:system_file:s0 {REMOTE}/system
mkdir -p {LIVE}/priv-app {LIVE}/permissions
chmod 0755 {LIVE} {LIVE}/priv-app {LIVE}/permissions
chcon u:object_r:system_file:s0 {LIVE} {LIVE}/priv-app {LIVE}/permissions
# Mirror all existing privileged-app directories with bind mounts so the
# running system sees its complete original app inventory plus Phonesky.
for source in /system/priv-app/*; do
    name=${{source##*/}}
    test "$name" != Phonesky
    if [ -L "$source" ]; then
        cp -a "$source" {LIVE}/priv-app/
    else
        test -d "$source"
        mkdir {LIVE}/priv-app/"$name"
        mount -o bind "$source" {LIVE}/priv-app/"$name"
    fi
done
mkdir {LIVE}/priv-app/Phonesky
mount -o bind {REMOTE}/system/priv-app/Phonesky {LIVE}/priv-app/Phonesky
cp -a /system/etc/permissions/. {LIVE}/permissions/
cp {REMOTE}/system/etc/permissions/privapp-permissions-m10-phonesky.xml {LIVE}/permissions/
chown -R 0:0 {LIVE}/permissions
chmod 0755 {LIVE}/permissions
find {LIVE}/permissions -type f -exec chmod 0644 {{}} \;
chcon -R u:object_r:system_file:s0 {LIVE}/permissions
mount -o bind {LIVE}/permissions /system/etc/permissions
/data/adb/magisk/busybox mount -o rbind {LIVE}/priv-app /system/priv-app
sha256sum /system/priv-app/Phonesky/Phonesky.apk
ls -ldZ /system/priv-app/Phonesky
'''
output = shell('su -mm -c ' + shlex.quote(command), timeout=70)
assert manifest['apk_sha256'] in output
after = shell('cat /proc/1/mountinfo; sha256sum /system/etc/permissions/*')
(BASE / 'mountinfo-after-systemless.txt').write_text(after + '\n')
record = {'time': datetime.now(timezone.utc).isoformat(), 'module': REMOTE,
          'live_mounts': ['/system/priv-app', '/system/etc/permissions'],
          'apk_sha256': manifest['apk_sha256'], 'module_files_verified': len(device_hashes),
          'microg_version_before': '0.3.18.252432', 'system_partition_written': False,
          'requires_framework_restart': True}
(BASE / 'systemless-install.json').write_text(json.dumps(record, indent=2) + '\n')
print(output, flush=True)
print('Systemless module and current-session mounts verified.', flush=True)
