[app]
# Buildozer configuration for the standalone offline Android game.
title = Элистинские панельки
package.name = elistinskiepanelki
package.domain = ru.panelki
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,txt,md,json,ttf
version = 1.0.0
requirements = python3,kivy,requests
orientation = portrait
fullscreen = 0
android.api = 35
android.minapi = 23
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
# Empty: Buildozer downloads its own SDK. GitHub Actions overrides both values with
# APP_ANDROID_SDK_PATH and APP_ANDROID_SKIP_UPDATE, which works only for keys listed here.
android.sdk_path =
android.skip_update = False

[buildozer]
log_level = 2
warn_on_root = 1
