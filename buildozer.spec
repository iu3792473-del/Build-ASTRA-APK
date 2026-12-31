[app]
title = ASTRA
package.name = astra
package.domain = org.astra.local
source.dir = .
source.include_exts = py
version = 0.1
requirements = python3,kivy
p4a.branch = master
p4a.bootstrap = sdl2

orientation = portrait
fullscreen = 0

[buildozer]
log_level = 2

[android]
android.permissions = INTERNET
android.api = 31
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a
android.accept_sdk_license = True
android.build_tools = 30.0.3
