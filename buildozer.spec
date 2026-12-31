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
android.archs = arm64-v8a
android.accept_sdk_license = True
android.skip_update = True
android.sdk_path = /usr/local/lib/android/sdk
android.ndk_path = /usr/local/lib/android/sdk/ndk/27.3.13750724
android.build_tools = 33.0.2
