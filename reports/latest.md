# Catalog refresh 2026-12-02

| Pack | Items | New | Updated | Removed | Failed |
|---|---|---|---|---|---|
| ai | 20 | 0 | 0 | 0 | 0 |
| apps | 23 | 0 | 0 | 0 | 0 |
| code | 375 | 0 | 11 | 0 | 0 |
| isos | 25 | 0 | 3 | 0 | 1 |
| knowledge | 689 | 0 | 0 | 0 | 0 |
| library | 248 | 0 | 0 | 0 | 0 |
| maps | 6 | 0 | 1 | 0 | 0 |
| medical | 45 | 0 | 3 | 0 | 0 |
| radio | 33 | 0 | 2 | 0 | 0 |
| scripture | 1304 | 0 | 7 | 0 | 0 |
| services | 25 | 0 | 7 | 0 | 0 |
| survival | 77 | 0 | 0 | 0 | 0 |
| tools | 30 | 0 | 2 | 0 | 0 |

## Updated in code

* `dart`: 3.14.1 to 3.14.2
* `devdocs_en_i3`: 2026-06 to 2026-11
* `devdocs_en_julia`: 2026-06 to 2026-11
* `git_for_windows`: 2.56.1.windows.1 to 2.56.1.windows.2
* `llvm`: 23.1.6 to 23.1.7
* `neovim`: 0.12.6 to 0.12.7
* `node`: 26.13.1 to 26.14.0
* `odin`: 2026-11a to 2026-12
* `python`: 20261124 to 20261201
* `tinygo`: 0.44.0 to 0.45.0
* `uv`: 0.13.10 to 0.13.12

## Updated in isos

* `arch`: 2026.11.01 to 2026.12.01
* `raspios_desktop`: 2026-10-06 to 2026-12-01
* `raspios_lite`: 2026-10-06 to 2026-12-01

## Updated in maps

* `planet_basemap`: 20261128 to 20261201

## Updated in medical

* `how_to_live_better_zh`: 2026-11-27 to 2026-11-30
* `librepathology_en_all.maxi`: 2026-09 to 2026-11
* `quickguidesformedicine_en_all`: 2026-06 to 2026-11

## Updated in radio

* `chirp`: f28d920 to 75918be
* `fcc_amateur_licenses`: 2026-11-22 to 2026-11-29

## Updated in scripture

* `bible_etr`: 2026-11-26 to 2026-12-01
* `bible_gvs`: 2026-11-26 to 2026-11-30
* `bible_itafb`: 2026-11-26 to 2026-12-01
* `bible_kwo`: 2026-11-09 to 2026-11-29
* `bible_nss`: 2026-11-27 to 2026-12-01
* `bible_ronBayash`: 2026-11-27 to 2026-12-01
* `bible_tdt`: 2026-11-27 to 2026-11-30

## Updated in services

* `img_adsb`: 6d77e136db65 to 180a86e59300
* `img_calibre`: 18b65a754ec1 to 4045c08f77e7
* `img_devdocs`: 8623d9b9c6c3 to 8860e42cf116
* `img_meshtastic`: 369cf3556168 to 303abdfa4175
* `img_openwebrx`: 5968bf3a4154 to a0b0c6b91693
* `img_routing`: ef30a71658c1 to dc1af2bbb61d
* `img_translate`: cd587072f9aa to ebb53bc483db

## Updated in tools

* `ffmpeg`: 2026-11-28 to 2026-11-30
* `llama_cpp`: b12843 to b12911

## Failed

These lines kept their last known good version where one existed.

* **isos** `collapseos`: FetchError: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'collapseos.org'. (_ssl.c:1081)> for https://collapseos.org/files/collapseos-latest.tar.gz

## Warnings

* **code** `llvm`: not in llvmorg-23.1.7, taken from an earlier release: macos-arm64 from llvmorg-23.1.5; assets there: ['clang+llvm-23.1.7-aarch64-pc-windows-msvc.tar.xz', 'clang+llvm-23.1.7-aarch64-pc-windows-msvc.tar.zst', 'clang+llvm-23.1.7-x86_64-pc-windows-msvc.tar.xz', 'clang+llvm-23.1.7-x86_64-pc-windows-msvc.tar.zst', 'clang-tools-extra_doxygen-23.1.7.tar.xz', 'clang_doxygen-23.1.7.tar.xz', 'flang_doxygen-23.1.7.tar.xz', 'LLVM-23.1.7-Linux-ARM64.tar.xz', 'LLVM-23.1.7-Linux-ARM64.tar.zst', 'LLVM-23.1.7-Linux-X64.tar.xz', 'LLVM-23.1.7-Linux-X64.tar.zst', 'LLVM-23.1.7-win64.msi', 'and 5 more']
* **isos** `home_assistant_os`: not in 18.5, taken from an earlier release: linux-x64 from 18.4; assets there: ['haos_rpi3-64-18.5.img.xz', 'haos_rpi3-64-18.5.raucb', 'haos_rpi4-64-18.5.img.xz', 'haos_rpi4-64-18.5.raucb', 'haos_rpi5-64-18.5.img.xz', 'haos_rpi5-64-18.5.raucb', 'haos_yellow-18.5.img.xz', 'haos_yellow-18.5.raucb']

