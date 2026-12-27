[app]
# Buildozer configuration for the standalone offline Android game.
title = Элистинские панельки
package.name = elistinskiepanelki
package.domain = ru.panelki
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,txt,md,json,ttf
# The APK gets these pictures through the settings below, the game does not need them.
source.exclude_dirs = icons,docs
version = 1.10
requirements = python3,kivy,requests
orientation = portrait
fullscreen = 0
# Android 8 and newer make the icon of two layers and cut it to the shape of the
# other icons. Android 7 shows icon.png as it is.
icon.filename = icons/icon.png
icon.adaptive_foreground.filename = icons/foreground.png
icon.adaptive_background.filename = icons/background.png
# Shown while the game starts: the dark loading screen with the title and an empty
# bar, so the picture Android shows before Python is up looks like the animated
# loading screen that continues it. The colour continues the edges of the picture.
presplash.filename = icons/presplash.jpg
android.presplash_color = #0B1220
android.api = 35
# Обновления: приложению нужна сеть, чтобы узнать о новой версии.
android.permissions = INTERNET
# Python 3.14, which python-for-android builds, does not support Android older than 7.0.
android.minapi = 24
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
# The latest python-for-android release (2026.05.09) fails when building for two
# architectures: https://github.com/kivy/python-for-android/issues/3411
# So use a fixed commit that has the fix. Go back to a release once there is a newer one.
p4a.branch = develop
p4a.commit = bb42398b3eb7cf4d8c156b0612d98dd46e76e43b
# Empty: Buildozer downloads its own SDK. GitHub Actions overrides both values with
# APP_ANDROID_SDK_PATH and APP_ANDROID_SKIP_UPDATE, which works only for keys listed here.
android.sdk_path =
android.skip_update = False

[buildozer]
log_level = 2
warn_on_root = 1
