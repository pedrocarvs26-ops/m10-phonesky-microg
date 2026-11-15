#!/usr/bin/env python3
"""Prepare a Phonesky-only Magisk module from the verified original Google APK."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import xml.etree.ElementTree as ET
import zipfile

BASE = Path(__file__).resolve().parent
MODULE = BASE / 'm10_phonesky'
APK_HASH = 'eb44d1c3754fb8c82c60dedccf2228662811e0d821e689e93532dd81b52b962f'
assert not MODULE.exists()
apk = BASE / 'Phonesky.apk'
assert hashlib.sha256(apk.read_bytes()).hexdigest() == APK_HASH
assert 'Verified using v3 scheme (APK Signature Scheme v3): true' in (
    BASE / 'apk-signature-verification.txt').read_text()

dump = (BASE / 'playstore-package-user-install.txt').read_text()
requested = {line.strip() for line in dump.split('requested permissions:', 1)[1]
             .split('install permissions:', 1)[0].splitlines() if line.strip()}
privileged = {}
for block in (BASE / 'permissions-inventory.txt').read_text().split('+ permission:')[1:]:
    name = block.splitlines()[0].strip()
    protection = re.search(r'protectionLevel:(\S+)', block)
    owner = re.search(r'\bpackage:(\S+)', block)
    if (name in requested and protection and 'privileged' in protection.group(1)
            and owner and owner.group(1) in ('android', 'com.android.providers.downloads')):
        privileged[name] = protection.group(1)
assert 'android.permission.MANAGE_USERS' in privileged
assert 'android.permission.INSTALL_PACKAGES' in privileged
assert 'android.permission.DELETE_PACKAGES' in privileged

# Match the microG integration's explicit denials for optional Google verifier,
# privileged identifiers and unconfirmed SMS, while allowing store management.
denied = {'android.permission.PACKAGE_VERIFICATION_AGENT',
          'android.permission.READ_PRIVILEGED_PHONE_STATE',
          'android.permission.SEND_SMS_NO_CONFIRMATION'}
permissions = ET.Element('permissions')
package = ET.SubElement(permissions, 'privapp-permissions', package='com.android.vending')
for name in sorted(privileged):
    ET.SubElement(package, 'deny-permission' if name in denied else 'permission', name=name)
ET.indent(permissions)
xml = ET.tostring(permissions, encoding='utf-8', xml_declaration=True) + b'\n'

app = MODULE / 'system/priv-app/Phonesky'
app.mkdir(parents=True)
shutil.copyfile(apk, app / 'Phonesky.apk')
perms = MODULE / 'system/etc/permissions'
perms.mkdir(parents=True)
(perms / 'privapp-permissions-m10-phonesky.xml').write_bytes(xml)
(MODULE / 'module.prop').write_text(
    'id=m10_phonesky\nname=M10 Play Store for microG\n'
    'version=54.1.11-29\nversionCode=85411120\nauthor=Local SO0G integration\n'
    'description=Original signed Google Play Store with Android 13 privileged permissions; uses existing microG.\n')
libs = []
with zipfile.ZipFile(apk) as archive:
    for info in archive.infolist():
        parts = info.filename.split('/')
        if (len(parts) != 3 or parts[0] != 'lib' or parts[1] not in ('arm64-v8a', 'armeabi-v7a')
                or not parts[2].endswith('.so')):
            continue
        abi = 'arm64' if parts[1] == 'arm64-v8a' else 'arm'
        target = app / 'lib' / abi / parts[2]
        target.parent.mkdir(exist_ok=True, parents=True)
        target.write_bytes(archive.read(info))
        libs.append(str(target.relative_to(MODULE)))
files = {str(p.relative_to(MODULE)): {'bytes': p.stat().st_size,
         'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}
         for p in sorted(MODULE.rglob('*')) if p.is_file()}
report = {'module_id': 'm10_phonesky', 'apk_sha256': APK_HASH, 'files': files,
          'permissions_allowed': sorted(set(privileged) - denied),
          'permissions_denied': sorted(set(privileged) & denied),
          'embedded_native_libraries': libs, 'microg_replaced': False}
(BASE / 'module-manifest.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({'files': len(files), 'allowed_privileged': len(report['permissions_allowed']),
                  'explicit_denials': report['permissions_denied'], 'native_libraries': len(libs)}, indent=2))
