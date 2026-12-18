[app]
# Buildozer configuration for the standalone offline Android game.
title = Элистинские панельки
package.name = elistinskiepanelki
package.domain = ru.panelki
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,txt,md,json
version = 1.0.0
requirements = python3,kivy,requests
orientation = portrait
fullscreen = 0
android.permissions =
android.api = 35
android.minapi = 23
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
