[app]
title = DocuMind
package.name = documind
package.domain = org.documind
source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,json,ttf
version = 1.0.0

requirements = python3,kivy==2.3.0,kivymd==1.2.0,asynckivy,asyncgui,materialyoucolor,pillow,opencv,numpy,pypdf,android

orientation = portrait
fullscreen = 0

android.permissions = CAMERA,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE,READ_MEDIA_IMAGES
android.api = 33
android.minapi = 21
android.ndk = 27b
android.sdk_path = /usr/local/lib/android/sdk
android.ndk_path = /usr/local/lib/android/sdk/ndk/27.3.13750724
android.build_tools_version = 34.0.0
android.accept_sdk_license = True
android.skip_update = True
android.archs = arm64-v8a
android.allow_backup = True
p4a.branch = master

[buildozer]
log_level = 2
warn_on_root = 1
