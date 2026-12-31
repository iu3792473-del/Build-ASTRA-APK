[app]
title = ASTRA
package.name = astra
package.domain = org.astra.local
source.dir = .
source.include_exts = py
version = 0.1
requirements = python3,kivy,llama-cpp-python

orientation = portrait
fullscreen = 0

[buildozer]
log_level = 2

[android]
android.permissions = INTERNET
android.api = 33
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a
android.build_tools = 33.0.2
android.accept_sdk_license = True
