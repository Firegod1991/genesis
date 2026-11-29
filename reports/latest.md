# Catalog refresh 2026-11-29

| Pack | Items | New | Updated | Removed | Failed |
|---|---|---|---|---|---|
| ai | 20 | 0 | 0 | 0 | 0 |
| apps | 23 | 0 | 3 | 0 | 0 |
| code | 375 | 0 | 3 | 0 | 0 |
| isos | 25 | 1 | 1 | 0 | 2 |
| knowledge | 689 | 0 | 2 | 0 | 0 |
| library | 248 | 0 | 0 | 0 | 0 |
| maps | 6 | 0 | 2 | 0 | 0 |
| medical | 45 | 0 | 1 | 0 | 0 |
| radio | 33 | 0 | 1 | 0 | 0 |
| scripture | 1304 | 1 | 13 | 0 | 0 |
| services | 25 | 0 | 3 | 0 | 0 |
| survival | 77 | 0 | 8 | 0 | 0 |
| tools | 30 | 0 | 4 | 0 | 0 |

## Updated in apps

* `keepassdx`: 4.5.8 to 4.5.9
* `localsend_android`: 1.18.2 to 1.19.0
* `trail_sense`: 8.2.0 to 8.3.0

## Updated in code

* `devdocs_en_deno`: 2026-05 to 2026-11
* `devhints.io_en_all`: 2026-08 to 2026-11
* `rust`: 1.100.0 to 1.100.1

## Updated in isos

* `clonezilla`: 3.3.3-37 to 3.3.5-3

## New in isos

* `firstlight`: Firstlight (starts any PC straight into Genesis from a USB stick)

## Updated in knowledge

* `crashcourse_en_all`: 2026-05 to 2026-11
* `wikipedia_sk_all.maxi`: 2026-08 to 2026-11

## Updated in maps

* `planet_basemap`: 20261125 to 20261128
* `planet_osm`: 2026-11-19 to 2026-11-26

## Updated in medical

* `how_to_live_better_zh`: 2026-11-25 to 2026-11-27

## Updated in radio

* `chirp`: 044c7d8 to f28d920

## Updated in scripture

* `bible_adz`: 2026-11-24 to 2026-11-25
* `bible_etr`: 2026-10-28 to 2026-11-26
* `bible_gvs`: 2026-11-24 to 2026-11-26
* `bible_jpnm`: 2026-11-14 to 2026-11-25
* `bible_kvg`: 2026-11-06 to 2026-11-26
* `bible_nss`: 2026-11-23 to 2026-11-27
* `bible_porbr2018`: 2022-03-08 to 2026-11-28
* `bible_rmyArli`: 2026-11-24 to 2026-11-25
* `bible_ronBayash`: 2026-11-24 to 2026-11-27
* `bible_tczchongthu`: 2026-11-23 to 2026-11-26
* `bible_tdt`: 2026-11-24 to 2026-11-27
* `bible_turytc`: 2026-11-15 to 2026-11-27
* `theographic`: a22047f to 4886c5a

## New in scripture

* `bible_itafb`: Italian: Italian Freedom Bible

## Updated in services

* `img_chat`: 5c3776545c24 to 4a714b5bca62
* `img_ollama`: 1cabd20e1762 to 7e8c7ba387b1
* `img_routing`: 89f33b5fb630 to ef30a71658c1

## Updated in survival

* `planisphere_20n`: 2026-06-02 to 2026-11-26
* `planisphere_20s`: 2026-06-02 to 2026-11-26
* `planisphere_30n`: 2026-06-02 to 2026-11-26
* `planisphere_35s`: 2026-06-02 to 2026-11-26
* `planisphere_40n`: 2026-06-02 to 2026-11-26
* `planisphere_50n`: 2026-06-02 to 2026-11-26
* `planisphere_60n`: 2026-06-02 to 2026-11-26
* `urban-prepper_en_all`: 2026-08 to 2026-11-27

## Updated in tools

* `ffmpeg`: 2026-11-25 to 2026-11-28
* `llama_cpp`: b12732 to b12843
* `ollama_runtime`: 0.40.18 to 0.40.19
* `orcaslicer`: 2.5.2 to 2.5.3

## Failed

These lines kept their last known good version where one existed.

* **isos** `firstlight`: no asset in Firegod1991/genesis downloads matched ['^firstlight-amd64\\.iso$']; assets: ['Genesis-Linux.tar.gz', 'Genesis-Mac.zip', 'Genesis-Windows.zip', 'SHA256SUMS']
* **isos** `collapseos`: FetchError: <urlopen error [SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'collapseos.org'. (_ssl.c:1081)> for https://collapseos.org/files/collapseos-latest.tar.gz

## Warnings

* **code** `llvm`: not in llvmorg-23.1.6, taken from an earlier release: macos-arm64 from llvmorg-23.1.5; assets there: ['clang+llvm-23.1.6-aarch64-pc-windows-msvc.tar.xz', 'clang+llvm-23.1.6-aarch64-pc-windows-msvc.tar.zst', 'clang+llvm-23.1.6-x86_64-pc-windows-msvc.tar.xz', 'clang+llvm-23.1.6-x86_64-pc-windows-msvc.tar.zst', 'clang-tools-extra_doxygen-23.1.6.tar.xz', 'clang_doxygen-23.1.6.tar.xz', 'flang_doxygen-23.1.6.tar.xz', 'LLVM-23.1.6-Linux-ARM64.tar.xz', 'LLVM-23.1.6-Linux-ARM64.tar.zst', 'LLVM-23.1.6-Linux-X64.tar.xz', 'LLVM-23.1.6-Linux-X64.tar.zst', 'LLVM-23.1.6-win64.msi', 'and 5 more']
* **isos** `home_assistant_os`: not in 18.5, taken from an earlier release: linux-x64 from 18.4; assets there: ['haos_rpi3-64-18.5.img.xz', 'haos_rpi3-64-18.5.raucb', 'haos_rpi4-64-18.5.img.xz', 'haos_rpi4-64-18.5.raucb', 'haos_rpi5-64-18.5.img.xz', 'haos_rpi5-64-18.5.raucb', 'haos_yellow-18.5.img.xz', 'haos_yellow-18.5.raucb']

