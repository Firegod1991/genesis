# Genesis

**Everything you need to begin again.**

[![CI](https://github.com/Firegod1991/genesis/actions/workflows/ci.yml/badge.svg)](https://github.com/Firegod1991/genesis/actions/workflows/ci.yml)
[![Monthly refresh](https://github.com/Firegod1991/genesis/actions/workflows/refresh.yml/badge.svg)](https://github.com/Firegod1991/genesis/actions/workflows/refresh.yml)
[![Dashboard assets](https://github.com/Firegod1991/genesis/actions/workflows/assets.yml/badge.svg)](https://github.com/Firegod1991/genesis/actions/workflows/assets.yml)
[![Starts on every machine](https://github.com/Firegod1991/genesis/actions/workflows/start.yml/badge.svg)](https://github.com/Firegod1991/genesis/actions/workflows/start.yml)

Genesis turns any computer into a self contained command center that keeps working when the internet, the power grid and the phone network do not. One catalog tracks the newest version of everything worth keeping: the world's knowledge, maps of the whole planet, where the water, hospitals, fuel and power are, the Bible from its ancient source languages to today, radio and mesh communications, local AI, programming toolchains and bootable operating systems. One command downloads and verifies it. A robot refreshes the catalog every month.

![The Genesis dashboard: an offline map with the nearest water, medical care, fuel, power and shelter listed by distance and bearing](docs/img/dashboard.png)

The repository holds the brain: the catalog and the tools. Your drive holds the vault: the content itself, from 24 GB to more than 2 TB depending on the tier you pick.

## See it

A robot takes every picture on this page from a small test vault, each time the dashboard changes. What you see is what runs. Click a picture to see it full size.

<table>
<tr>
<td width="50%" valign="top"><a href="docs/img/home.png"><img src="docs/img/home.png" alt="The front door: one question box and a tile for every section"></a><br><b>The front door.</b> One box. Type what you need.</td>
<td width="50%" valign="top"><a href="docs/img/search.png"><img src="docs/img/search.png" alt="Results for clean water from the manuals, the books and the pages inside the books"></a><br><b>One question, every shelf.</b> Manuals, books and the pages inside the books.</td>
</tr>
<tr>
<td width="50%" valign="top"><a href="docs/img/manuals.png"><img src="docs/img/manuals.png" alt="Shelves of manuals, each with its cover"></a><br><b>Manuals with their covers.</b> Written by the agencies that teach these skills.</td>
<td width="50%" valign="top"><a href="docs/img/plants.png"><img src="docs/img/plants.png" alt="The plant guides, with the rules to read before eating anything"></a><br><b>Plants, region by region.</b> The rules that keep you alive come first.</td>
</tr>
<tr>
<td width="50%" valign="top"><a href="docs/img/library.png"><img src="docs/img/library.png" alt="The library: books for survival, repair and medicine"></a><br><b>The library.</b> Every book opens with one click.</td>
<td width="50%" valign="top"><a href="docs/img/reader.png"><img src="docs/img/reader.png" alt="A book open inside the dashboard"></a><br><b>Read it right there.</b> With its pictures and its own search.</td>
</tr>
<tr>
<td width="50%" valign="top"><a href="docs/img/scripture.png"><img src="docs/img/scripture.png" alt="Scripture from the Hebrew, Greek and Latin sources to English"></a><br><b>Scripture.</b> From the Hebrew, Greek and Latin sources to today.</td>
<td width="50%" valign="top"><a href="docs/img/radio.png"><img src="docs/img/radio.png" alt="Distress and calling frequencies"></a><br><b>Radio.</b> Who to call, on what frequency, and how.</td>
</tr>
</table>

<table>
<tr>
<td width="74%" valign="top"><a href="docs/img/night.png"><img src="docs/img/night.png" alt="Night vision mode: the whole screen in red light"></a><br><b>Night vision.</b> Red light, so reading a map in the dark does not cost you your night eyes.</td>
<td width="26%" valign="top"><a href="docs/img/phone.png"><img src="docs/img/phone.png" alt="The front door on a phone"></a><br><b>On any phone.</b> Every phone on the same network opens the same pages.</td>
</tr>
</table>

## What is in the catalog

2,824 items at launch (November 2026). The full list with versions and sizes is generated into [docs/CATALOG.md](docs/CATALOG.md) on every refresh.

| Pack | What you get |
|---|---|
| **Knowledge** | Wikipedia in 318 languages, Wikivoyage, Wikibooks, Khan Academy, Stack Exchange, textbooks |
| **Medical** | WikiMed in 26 languages, MDWiki, MedlinePlus, NHS medicines, military medicine, veterinary references, the WHO monographs on medicinal plants, an evidence graded guide to emergencies |
| **Survival** | US Army field manuals, Ready.gov, water, food and post disaster libraries, iFixit repair guides, the Survivor Library, and a field skills shelf of primary source manuals (see below) |
| **Maps** | The whole planet as offline vector maps, cut to any region in minutes, plus worldwide survival layers |
| **Scripture** | 1,296 Bible translations in 1,024 languages from eBible.org, starting with the Hebrew, Greek, Latin and Coptic sources, plus the people, places and events of the Bible as linked data |
| **Library** | Project Gutenberg in about one hundred languages, Wikisource, sheet music |
| **Radio** | SDR receivers, ham digital modes, Winlink, Meshtastic, MeshCore and Reticulum firmware and apps, the FCC callsign database, satellite orbits and pass prediction, a decoder for weather stations and other wireless sensors, shortwave schedules |
| **Code** | The newest stable Go, Rust, Python, Node, Zig, Java, .NET, Julia, Dart, Kotlin and more as offline archives for Linux, Windows and macOS, editors, and documentation for 240 languages and frameworks |
| **Operating systems** | Ubuntu, Debian, Mint, Kali, Tails, Arch, Fedora, Alpine, Proxmox, OpenWrt, Raspberry Pi OS and rescue disks, each pinned to its newest release and official checksum |
| **Local AI** | Current open models sized for a Raspberry Pi, a gaming GPU or a workstation, with medical, translation, coding, reasoning, document reading and speech models |
| **Phone apps** | Android apps to side load over the hotspot: offline maps, mesh messaging, file sharing, calls on the local network, readers, survival tools |
| **Tools** | Portable readers, USB writers, file sharing, encryption, text recognition, CAD and 3D printing, backup and capture tools for every desktop platform |
| **Services** | 25 container images behind the dashboard, each checked monthly |

## Tiers

Tiers are cumulative, and the starter is a part of seed. Sizes are for English content on Linux; more languages add more.

| Tier | Size | For |
|---|---|---|
| **starter** | about 1.1 GB | A first look. Every manual of seed, ten books, a world map and the Bible. |
| **seed** | about 24 GB | A USB stick or a Raspberry Pi. The essentials in every pack. |
| **ark** | about 780 GB | A 1 TB drive. Full Wikipedia with images, field manuals, every toolchain. |
| **eden** | about 2 TB | Everything, including the full detail planet map and the largest libraries. |

## Start it

Download it, unpack it, double click **Start Genesis**. No Docker, no account, and nothing to install.

| Your machine | Download | Then |
|---|---|---|
| **Windows** 10 or 11 | [Genesis-Windows.zip](https://github.com/Firegod1991/genesis/releases/latest/download/Genesis-Windows.zip) | Unpack it, open the Genesis folder and double click **Start Genesis**. Python is inside the download. |
| **Mac**, Apple silicon or Intel | [Genesis-Mac.zip](https://github.com/Firegod1991/genesis/releases/latest/download/Genesis-Mac.zip) | Open the Genesis folder, right click **Start Genesis.command** and choose **Open**. After that a double click is enough. |
| **Linux PC or Raspberry Pi** | [Genesis-Linux.tar.gz](https://github.com/Firegod1991/genesis/releases/latest/download/Genesis-Linux.tar.gz) | Unpack it, open the Genesis folder and double click **Start Genesis**. If the desktop asks, allow it to launch. |

Each download carries a **HOW TO START** page for its system. The [releases page](https://github.com/Firegod1991/genesis/releases/latest) has all three and their SHA 256 sums. They are rebuilt from every change, and each one is unpacked and started on its own kind of machine before it goes up.

The first start asks one question. Press Enter for the second answer:

1. **Starter**, about 1.1 GB: every manual and plant guide, ten books with the best of Wikipedia, a map of the world and the Bible.
2. **Starter and the assistant**: the starter, and a local AI sized to the machine. Qwen 3.5 4B on a laptop or a Raspberry Pi 5, Qwen 3.5 9B on a PC with 24 GB of memory or more, with the Ollama that runs it. It answers with no internet and without the usual refusals. With the 4B that is about 3.5 GB more on a Mac and 5 GB more on Windows, Linux or a Pi.
3. **Seed**, about 24 GB: the essentials of every pack, and the assistant.
4. Nothing yet.

Then Genesis opens in your browser. Everything it brings down lands in a `vault` folder inside the Genesis folder.

**On a Mac**, the first open of a download from the internet is stopped until you say so: right click, **Open**, **Open**. On macOS 15 and newer, if there is no Open button, go to System Settings, Privacy and Security, and choose **Open Anyway**. If the Mac offers to install the command line developer tools, say **Install**: they bring Python.

**On Windows**, if SmartScreen says it protected your PC, choose **More info**, then **Run anyway**. Windows may ask whether to let Python and the book reader through its firewall. Yes lets the phones on your network open Genesis. No keeps it to this PC.

Stop it with **Stop Genesis**. If another program already uses port 8080, Genesis takes the next free port and tells you which.

### On a phone

Genesis runs on a computer, and every phone on the same network uses it: the maps, the manuals, the library, scripture and the assistant, all in the phone's browser with nothing installed.

1. Start Genesis on the computer or the Pi.
2. Join the phone to the same WiFi, or to the computer's hotspot when there is no WiFi at all.
3. Point the phone's camera at the code on the Genesis home page.
4. To keep it, choose **Add to Home Screen** (Safari's Share button on an iPhone, the browser menu on Android). Genesis then opens from its own icon whenever the phone is on that network.

No WiFi at all? On a Raspberry Pi or a Linux PC, `genesis hotspot` makes the box a WiFi network of its own. The home page then shows a code a phone camera joins that WiFi with, and most phones open Genesis by themselves once they join. `genesis hotspot stop` puts the box back on its usual WiFi. See [docs/OFFLINE.md](docs/OFFLINE.md).

The Android apps in the catalog (offline maps, mesh messaging, readers) come down to the vault and install from the **Programs** page. A Genesis app of its own for the phone, one that keeps a chosen part of the library on the phone itself, is in development.

### With git

On a Raspberry Pi, a Linux PC or a Mac with Apple's command line tools, two lines do the same as the download:

```sh
git clone https://github.com/Firegod1991/genesis
sh genesis/bin/genesis start
```

| Machine | What runs | How it was proven |
|---|---|---|
| Raspberry Pi 5, and Linux on ARM | The front door, manuals, maps, scripture, the book reader and the assistant | Started on every change on an ARM machine at GitHub, the kind of processor a Pi 5 has, and the assistant from the vault asked a question there. The 4B on a real drive filled for a Pi 5 answered from that drive on a Linux PC. Not yet on a Pi itself |
| Linux PC | The same | Started on every change, and by hand from a real drive of more than 400 books |
| Mac, Intel or Apple silicon | The same | Started on every change on an Intel Mac and an Apple silicon Mac, with the Python 3.9 that Apple's tools install. The assistant from the vault is asked a question on the Intel Mac. The Apple silicon Macs GitHub rents are virtual, and their virtual GPU cannot run the model, so the assistant on Apple silicon waits for a report from a real Mac |
| Windows | The same | Started on every change by its launcher, the download started with no Python installed on the PC, and the assistant from the vault asked a question |

The assistant runs from the vault on every one of them: Genesis brings down the Ollama that Ollama publishes to run with no install, and the models come straight from the Ollama registry, each file checked against its SHA 256. An Ollama already installed on the machine keeps running beside it, with its own models.

### More than the starter

Open **Get more** in Genesis: every shelf is listed with what each step of it costs on this drive. Tick what you want, press Download and watch it come down, each file checked as it lands. Or from a terminal:

```sh
genesis fetch --tier seed       # the essentials of every pack, about 24 GB
genesis plan --tier ark         # what a tier costs in disk space before you commit
genesis doctor                  # what this machine can carry
genesis update                  # newer versions of what you have
```

`genesis` here is `sh bin/genesis` in the Genesis folder on a Pi, a Linux PC or a Mac, and `genesis` typed in the Genesis folder on Windows. Put the vault on another drive with `--vault /path/to/folder` or `export GENESIS_VAULT=/path/to/folder`.

### The full station, with Docker

On Debian, Ubuntu or Raspberry Pi OS, `install.sh` adds the `genesis` command, Docker if you agree, and the services behind the dashboard: chat, notes, file sharing, radio receivers and more.

```sh
git clone https://github.com/Firegod1991/genesis
cd genesis
bash install.sh                 # base packages, Docker if you agree, the genesis command
genesis fetch --tier seed       # download and verify, four files at a time
genesis up core                 # dashboard at http://localhost:8080
genesis timer                   # update everything once a month
```

Filling a drive on one machine for another? Name the machine it is for. `genesis fetch --tier seed --platform linux-arm64,android` loads a drive for a Raspberry Pi from any computer. A program that has no build for the machines you name comes as its source, so nothing in the tier is left behind, and a program published only for another system is passed over and never counted as installed. The AI models come straight from the Ollama registry into the vault, with no Ollama needed on that computer and never into your own model library.

## No Docker, no internet: start it from the drive

A drive filled with Genesis starts on a Raspberry Pi with nothing but the drive, a screen and a keyboard.

```sh
genesis ready                   # once, while you still have a connection
genesis start                   # the front door at http://localhost:8080, the book reader and the assistant
genesis stop
```

`genesis ready` unpacks the Kiwix server, Ollama and 7-Zip the drive carries, for the Pi and for PCs, writes the list of books so the reader opens hundreds of them in a second, draws a cover for every manual and puts a **Start Genesis** icon and a page that says how to use the drive at the top of it. `genesis start` needs only Python 3, which Raspberry Pi OS has: no Docker, no install, no network.

The page it opens asks one question, *What do you need?*, and searches the manuals, the books and the pages inside the books. Behind it are shelves of manuals with their covers, the plant guides region by region under the rules that keep you alive, the library, the map, scripture, a notebook kept on the drive, and an assistant that runs on the box and reads the library before it answers. See [docs/OFFLINE.md](docs/OFFLINE.md).

## Firstlight: any PC, straight into Genesis

*And God said, Let there be light: and there was light.* Genesis 1:3

Firstlight is a USB stick that starts a PC straight into Genesis. Nothing is installed on the PC and nothing on its own disk is touched. Switch the PC on with the stick in it: the Genesis drive is found by itself, the library, the maps and the assistant start from it, and a console on the screen asks what you need. Answers come from the books on the drive, with the book each one came from. Phones join its WiFi for the maps and the rest.

| | |
|---|---|
| **Download** | [firstlight-amd64.iso](https://github.com/Firegod1991/genesis/releases/latest/download/firstlight-amd64.iso), about 400 MB, with its SHA 256 sum beside it |
| **Write it** | Rufus in DD Image mode, balenaEtcher, Raspberry Pi Imager or `dd`. `sudo genesis bootstick` puts it first on a Ventoy stick |
| **Starts** | Any 64 bit PC, old BIOS or UEFI, Secure Boot on or off, and virtual machines |
| **On a Raspberry Pi 5** | `sudo sh genesis/boot/install.sh` makes the Pi start straight into the same console |

Type a question, or `/find` to search with no assistant, `/read 2` to read a source on the screen, `/phone` for the QR codes that bring a phone in, `/night` for red light and `/off` to power off with the drive let go cleanly. Every change builds the image from scratch and starts it in a virtual PC with an old BIOS, with UEFI and with Secure Boot on, beside a Genesis drive, before it is published. See [docs/FIRSTLIGHT.md](docs/FIRSTLIGHT.md).

## Your own papers, and a way back in

A drive like this needs two things a library does not give it.

**A safe.** `genesis safe` keeps a family's own papers on the drive behind one passphrase: identity papers, deeds, medical records, pictures of what cannot be replaced. Locked, it is one encrypted 7-Zip file (AES 256, the names of the files hidden with the rest) that any computer with 7-Zip can open with the same passphrase. Open, it is an ordinary folder that lives in memory and never on a disk. `genesis ready` puts a **Genesis Safe** icon at the top of the drive: double click it to open the safe, and again to lock it. Nobody can recover a forgotten passphrase. See [docs/SAFE.md](docs/SAFE.md).

**A boot stick.** The drive opens on Linux. For a computer whose own system is dead, or one that runs only Windows, `sudo genesis bootstick` turns a USB stick into one that starts any PC, with Ventoy and the live systems the drive already carries, Firstlight first. Start the PC from the stick and pick Firstlight: Genesis comes up from the drive by itself. Or pick a desktop, plug in the drive, and Start Genesis runs as it does anywhere. `sudo genesis bootstick --pi` writes Raspberry Pi OS to a spare card and reads it back, for the day the card in the Pi wears out. Both refuse to touch anything but a stick or a card. See [docs/BOOTSTICK.md](docs/BOOTSTICK.md).

## Find water, care, fuel and power with no network

Genesis builds **survival layers** from OpenStreetMap: drinking water, springs and wells, hospitals, clinics and pharmacies, fuel stations, power plants and substations, shelters, fire and police stations, supply stores, communications towers, airfields and harbors.

```sh
genesis fetch --id survival_layers_world       # the whole world, prebuilt monthly
genesis poi build --region us/california       # or build any region yourself
genesis poi nearest --lat 43.7384 --lon 7.4246 --cat water
```

```
   0.00 km N   water     drinking_water   Fontaine du Port  (43.73840, 7.42460)
   0.26 km NE  water     spring           unnamed  (43.74000, 7.42700)
```

The dashboard shows the same thing on a map and lists the nearest of each need by distance and compass bearing, so you can walk there with a compass. **Walk** or **Drive** beside each place finds the way along the roads and paths of the map on the drive, turn by turn, with no internet and no routing server.

## Field skills

The seed tier carries a shelf of manuals from the agencies that wrote them, as plain PDF files the dashboard serves to any phone or laptop on the hotspot.

| Skill | What is on the shelf |
|---|---|
| Staying alive | The US Army survival manual: water, food, fire, shelter, medicine, movement |
| Plants | Edible plant guides for every region of the United States (table below), a guide to edible and poisonous mushrooms, the USDA guide to poisonous plants |
| Plant medicine | The four volumes of WHO monographs on medicinal plants: uses, evidence, doses, dangers |
| Game and fish | The North American trapper education manual, field dressing and storing meat, basic fishing |
| Water | WHO technical notes on making water safe, cleaning wells and tanks, and sanitation |
| Finding your way | Basic Land Navigation from the National Wildfire Coordinating Group: maps, compass, GPS |
| Pocket guides | Genesis's own short guides, written plain to read in a hurry: [first aid](guides/health/first_aid.md), [water](guides/water/water.md), [fire and shelter](guides/fieldcraft/fire_and_shelter.md), [finding your way when lost](guides/navigation/lost.md), [reading the weather](guides/fieldcraft/weather.md), [eight knots](guides/fieldcraft/knots.md), [the radio card](guides/disaster/radio_card.md) and a [family emergency plan](guides/disaster/family_plan.md) to fill in. The dashboard also prints all of them as one booklet for the go bag |
| The rifle | The Marine Corps Rifle Marksmanship manual: safe handling, and cleaning and care in heat, cold, wet and desert |
| The sky as clock and calendar | Printable star wheels for seven latitudes, Stellarium for the desktop, Sky Map for the phone |

```sh
genesis fetch --tag fieldcraft        # only this shelf, about 0.8 GB
```

A star wheel shows which constellations are up at any date and hour. Turn it until it matches the sky: with the date you read the hour, with the hour you read the date.

### Edible plants by region

No single free book covers every edible plant in the United States, so the shelf carries the best free source found for each region and two books that span the country.

| Region | On the shelf |
|---|---|
| Whole country | Useful Wild Plants of the United States and Canada (1920), and the USDA list of 1,112 food plants with the part eaten and how it was prepared |
| Northeast | Edible wild greens of Maine. Iroquois food plants, with how corn, beans and squash were grown, stored and cooked |
| Great Lakes | Plants used by the Chippewa, wild rice and maple sugar among them |
| Southeast | A foraging primer from Mississippi State University with a table of common wild food plants |
| Midwest | Wild Edibles of Missouri |
| Great Plains | Plants of the Missouri River tribes. About 80 plains plants with photos from the USDA |
| Rocky Mountains | The wild berries and other wild fruit of Wyoming, inside a home canning manual written for high altitude |
| Southwest | Desert Foods from the University of Arizona |
| California | Plants of the Cahuilla in the southern desert. Plants of the Island Chumash on the coast |
| Pacific Northwest | The Forest Service guide to about 60 forest plants and mushrooms |
| Alaska | The Forest Service pocket guide to flowers and berries of the coastal forests |
| Hawaii and the Pacific | The War Department manual of emergency food plants and poisonous plants |
| Puerto Rico and the Virgin Islands | The Navy guide to edible and poisonous plants of the Caribbean |

The modern guides teach you to recognize a plant. The older books record what people ate and how they prepared it, which matters as much: acorns must be leached and pokeweed boiled in changes of water before either is safe to eat. Alaska, the Southeast and the Rocky Mountains are the thinnest regions here, and better free guides are welcome.

## Maps of anywhere

```sh
genesis fetch --id world_overview --id map_assets   # every country at low zoom, with fonts
genesis maps region --region us/california          # full street detail for one region
genesis maps region --name home --bbox -122.6,37.2,-121.7,38.0
genesis fetch --id planet_basemap                   # or the entire planet, about 140 GB
```

Regions are cut straight out of the newest daily planet build using HTTP range requests. A city takes seconds. Nothing but the area you asked for is downloaded.

## Scripture

```sh
genesis fetch --pack scripture --tier seed      # sources and landmark translations
genesis fetch --pack scripture --tier ark       # every public domain translation
genesis fetch --pack scripture --tier eden --lang '*'   # every language
```

Seed carries the Westminster Leningrad Codex, the Septuagint, the Greek New Testament in five editions, the Clementine Vulgate and the Coptic New Testament, then Wycliffe, Tyndale, Geneva, King James, Douay Rheims, Young, Darby, the American Standard, the World English Bible and major world languages. The dashboard serves them as readable pages. Seed also carries [Theographic Bible Metadata](https://github.com/robertrouse/theographic-bible-metadata): more than 3,000 people, about 1,300 places and a timeline of events, each linked to its verses, as open data for anyone building study tools. Details in [docs/SCRIPTURE.md](docs/SCRIPTURE.md).

## From GitHub in China

Some of the best work for a kit like this is written in Chinese. Genesis carries it, with the names and notes in English.

| Project | What it is |
|---|---|
| How to Live Better (高性价比人生指南) | A guide to emergencies, health and money in which every rule names its cost, its benefit and the study behind it. Seed carries a reader's English translation as a PDF and as one searchable page |
| HowToCook (程序员做饭指南) | 374 recipes written like engineering documents, in the public domain. In Chinese |
| Umi-OCR | Reads text out of photos, screenshots and scans with no internet |
| GLM-OCR, DeepSeek R1, Qwen | Open models from Z.ai, DeepSeek and Alibaba for reading documents, reasoning and everyday questions |
| OrcaSlicer | Prepares 3D prints for almost any printer |
| RustDesk | Remote desktop between machines on the same network |
| Ventoy | One USB stick that boots many operating systems |
| Classical Chinese poetry | 55,000 Tang and 260,000 Song poems |

```sh
genesis fetch --id how_to_live_better_en --id how_to_live_better_en_page   # the English guide
genesis fetch --lang eng,zho                                               # add what is in Chinese
```

Start with chapter 13 of the guide, Emergencies: what to do first. Its laws, prices and phone numbers are those of China, and the translation is a reader's work that the authors have not reviewed.

## Services

`genesis up` takes any mix of profiles:

| Profile | Starts |
|---|---|
| `core` | Dashboard, Kiwix library, file browser |
| `ai` | Ollama, Open WebUI, offline translation |
| `tools` | CyberChef, IT Tools, notes, PDF tools, supply inventory |
| `library` | Kolibri courses, Calibre ebooks, Jellyfin media |
| `dev` | DevDocs, a browser code editor, Git hosting |
| `comms` | Local text chat, Mumble voice, Meshtastic web client |
| `radio` `adsb` `ais` | Web SDR receiver, aircraft tracker, ship tracker (one SDR dongle each) |
| `routing` | Offline turn by turn routing engine |

The dashboard has a night vision mode that switches the whole screen to red light, so reading a map at night does not cost you your dark adapted eyes.

## It stays current by itself

* **On GitHub:** a workflow runs on the first of every month. It resolves the newest release of every item from the upstream source (Kiwix, eBible, GitHub releases, distribution checksum files, model and container registries), rewrites the lock files, regenerates the catalog page and publishes a dated release with what changed. A line that fails keeps its last known good version and is listed in [reports/latest.md](reports/latest.md).
* **One click:** a copy from the downloads page says on its home page when a newer release is out, and **Update Genesis** on Get more brings down only the files that changed, each checked before anything is replaced, with the vault left as it is. The same card brings newer versions of the books and maps on the drive. Nothing to download again.
* **On your box:** `genesis timer` installs a monthly timer. When there is a connection it pulls the new catalog, downloads what changed, verifies checksums and removes the versions it replaced. When there is no connection it does nothing and everything keeps working.
* **Sealed:** `genesis seal` writes the container images, the code and a SHA 256 manifest of everything Genesis put on the drive into the vault, so the drive alone can rebuild the whole system on a new machine with no internet. `genesis verify` re checks the drive for bit rot any time.

More in [docs/UPDATING.md](docs/UPDATING.md).

## The data repository

[genesis-vault](https://github.com/Firegod1991/genesis-vault) builds the heavy data once a month and publishes it as release files: the worldwide survival layers, the world overview map and scripture bundles. That keeps this repository small and keeps the data licenses (ODbL for OpenStreetMap, each translation's own terms) apart from the code license.

## Where this came from

Genesis stands on four projects. Each is worth using on its own.

| Project | Best at | What Genesis adds |
|---|---|---|
| [Project NOMAD](https://github.com/Crosstalk-Solutions/project-nomad) | A polished management interface for an offline knowledge and AI server | Radio, operating systems, toolchains, scripture, survival layers, Raspberry Pi and non Docker use |
| [Offgrid Tools](https://github.com/psyb0t/offgrid-tools) | A wide grab bag: AI, Kiwix, chat, APKs, ISOs | Automatic newest version resolution with checksums, tiers, a dashboard |
| [EmComm Tools OS](https://github.com/thetechprepper/emcomm-tools-os-community) | A complete ham radio field operating system | Genesis does not replace it. Use it for serious radio work; Genesis carries the radio software and data alongside everything else |
| [Doomsday Cyberdeck](https://github.com/EzioDEVio/Doomsday-Cyberdeck) | A physical Raspberry Pi build in a hard case | Software that runs on that hardware; see [docs/HARDWARE.md](docs/HARDWARE.md) |

Full credits in [CREDITS.md](CREDITS.md).

## Status

Genesis is new. This is what has and has not been proven.

**Tested on every change**, in continuous integration and against live sources:

* the catalog resolvers, downloads with checksum verification, survival layer builds with osmium and map extraction from the live planet build
* the dashboard in a headless browser, page by page, and its API
* the start with no Docker on a Linux PC, on Linux on ARM, on Windows, on an Intel Mac and on an Apple silicon Mac: the front door, the book reader, search inside the books, a manual and scripture each answering, with the Python each machine came with, from 3.9 to 3.14
* a first start on a fresh copy that brings down the starter
* the compose files, and the core services started from a real vault
* the published world data fetched and queried on a clean machine
* a way on foot and by car along the real roads of Monaco, from the map cut out of the live planet build
* downloads chosen on the Get more page, started, followed and stopped, and the box's own WiFi, with NetworkManager stood in for
* Firstlight built from scratch and started in a virtual PC with an old BIOS, with UEFI and with Secure Boot on, beside a Genesis drive: the drive found, Genesis up from it, a question answered from the library with its sources, and a clean power off
* updates against a stand in for GitHub: an older copy brought up to date file by file, a file that comes down wrong changing nothing, never a step back to an older release, and the dashboard starting again with the new version

**Tested by hand:**

* a full `ark` fill on a 2 TB drive: 644 items and 409 books in 1.04 TB, each checked against its publisher's checksum, then made ready and sealed
* the start with no Docker from that drive on a PC: every one of the 409 books opening in the reader, and search answering from the pages inside them
* the Windows launchers on Windows 11 from the ZIP, with the assistant answering through the PC's own Ollama
* the Windows download on Windows 11 with every installed Python out of reach: the assistant and its model brought down straight from the Ollama registry, Ollama run from the vault beside the PC's own on a port of its own, and Qwen 3.5 2B answering at about 16 tokens a second on the processor alone; Genesis moved itself to another port when 8080 was taken, offered a phone its address, and stopped everything it started
* Get more on the Windows download on Windows 11: the phone apps shelf (13 apps, 417 MB) and the medical seed step (2 GB) brought down from the page, every file checked; Stop part way ended the download and every program it had started, and a second Download went on from where it stopped; the new books opened in the running reader with no restart; the same requests from the laptop's own network address, as a phone's would come, were refused
* the way on foot and by car across a map of Monaco cut on that PC, along the real streets, each in under half a second
* the safe with the real 7-Zip on Linux and on Windows
* the boot stick and the spare card on disk images: Ventoy installed by its own installer with a live system copied and compared, and Raspberry Pi OS written, read back and its boot files found in place

**Not yet tested on real hardware:** the radio profiles with an actual SDR, the NVIDIA GPU path, a Raspberry Pi itself, the box's own WiFi (`genesis hotspot`) on a real WiFi card, Firstlight on a real PC, and a boot stick or a spare card made on a physical stick or card and started on a real machine. The first report from a real Pi is welcome.

## Read this before you rely on it

* **Radio.** Listening is legal for most people in most places. Transmitting on amateur and GMRS frequencies needs a license. Know your local law.
* **Medical.** The medical library and the medical AI models are references. They can be wrong and they do not replace training or a clinician.
* **Wild food and plant medicine.** Never eat a plant or mushroom you cannot name with certainty. A guide written for one region can mislead in another, and a plant medicine can harm at the wrong dose or beside other medicine. The older books on the shelf use the plant names of their own time and describe some foods that are poisonous until prepared the traditional way. Confirm every plant in a current picture guide, or with someone who knows it, before you eat it.
* **Security.** The services have no login by default. Run Genesis on a network you control. Never expose it to the internet.
* **Licenses.** The code here is MIT. Every catalog item keeps its own license, shown in the catalog. Map data is © OpenStreetMap contributors under the ODbL.

## Contributing

Genesis is open to everyone. Pick the way that fits you.

* **Suggest something.** No code and no git needed. [Open a suggestion](https://github.com/Firegod1991/genesis/issues/new/choose), paste the link and say why it matters.
* **Add it yourself.** Adding content is one line of JSON in `catalog/packs/`. Open the pack file on GitHub, press the pencil icon, add your line and send the pull request. [CONTRIBUTING.md](CONTRIBUTING.md) shows how.
* **Test it on real hardware.** A Raspberry Pi, a GPU, a radio. [Report what happened](https://github.com/Firegod1991/genesis/issues/new/choose), including when it simply worked.
* **Build a feature.** The [roadmap](ROADMAP.md) lists what is planned.

The test suite runs on every pull request and a maintainer reads it before it goes in.
