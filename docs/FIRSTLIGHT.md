# Firstlight: power on, and Genesis is there

*And God said, Let there be light: and there was light.* Genesis 1:3

Firstlight is a small system on a USB stick that starts a PC straight into Genesis. Switch the PC on with the stick in it, and a few seconds later the screen asks what you need. It finds the Genesis drive by itself, starts the library, the maps and the assistant from it, and answers from the books, saying which book each answer came from. Phones join its WiFi for the full dashboard with the maps.

Nothing is installed on the PC and nothing on its own disk is touched. Take the stick out and the PC is as it was.

```
  █▀▀▀ ▀█▀ █▀▀▄ ▄▀▀▀ ▀▀█▀▀ █    ▀█▀ ▄▀▀▀ █  █ ▀▀█▀▀
  █▀▀   █  █▀█   ▀▀▄   █   █     █  █ ▀█ █▀▀█   █
  ▀    ▀▀▀ ▀  ▀ ▀▀▀    ▀   ▀▀▀▀ ▀▀▀  ▀▀▀ ▀  ▀   ▀

  And God said, Let there be light: and there was light.  Genesis 1:3
  ────────────────────────────────────────────────────────────────────────────
  • Looking for the Genesis drive
  • Found My Passport (sdb, ext4, 7.6 GB): 10 books, 1 model
  • Starting the library, the maps and the assistant
  √ Genesis is up 116.3 s after power on

  Genesis    My Passport (sdb, ext4, 7.6 GB): 10 books, 1 model
  Assistant  qwen3:0.6b

  Ask anything. The answer comes from the books on the drive, with where it came
  from. /help lists the rest.

ask » How do I make water safe to drink?

  From the excerpts, the answer is:
  Find it, make it safe, store it.
  The full guides from the EPA and the WHO are on the same shelf.
  • Keep at least one gallon a day for storage.
  • Store at least two weeks if possible.
  • Store in food grade containers.
  • Use boiling, bleach, or chlorine dioxide tablets.
  • Use filters for camping.
  • Use the sun to store water.
  • Always check for signs of too little water (dark urine, headache, dry
    mouth, confusion).

  From the library  (/read and a number opens one)
   1  Water: find it, make it safe, store it  · manual
   2  Drinking Water, Sanitation and Hygiene in Emergencies: 15 technical notes (WHO and WEDC)  · manual
   3  EPA: Emergency Disinfection of Drinking Water  · manual
  qwen3:0.6b · 11.9 tokens a second · first word after 9 s · 19 s in all
```

Both halves are real: the start from a virtual PC with no hardware acceleration, where everything takes many times longer than on a real PC, and the answer from the same drive on a PC, with the smallest model there is. A drive filled for a Raspberry Pi 5 carries Qwen 3.5 4B, and a PC with 24 GB of memory gets the 9B: both write better answers than this one, which mixes storing water up with making it safe.

## Make the stick

Download **firstlight-amd64.iso** from the [releases page](https://github.com/Firegod1991/genesis/releases/latest/download/firstlight-amd64.iso) and write it to any USB stick of 1 GB or more. Everything on the stick is erased.

| From | With |
|---|---|
| Windows | [Rufus](https://rufus.ie): pick the stick and the image, and choose **DD Image** mode when it asks. Or balenaEtcher, or Raspberry Pi Imager (Use custom) |
| Mac | balenaEtcher or Raspberry Pi Imager |
| Linux, or the Genesis box | `sudo dd if=firstlight-amd64.iso of=/dev/sdX bs=4M conv=fsync status=progress` |
| A Genesis drive | `sudo genesis bootstick` makes a Ventoy stick with Firstlight first on it, from the copy in `vault/isos`, next to Debian Live and the rescue disks |

Each image comes with its SHA 256 sum, and the drive keeps a copy once `genesis fetch` has brought it (it is in the seed tier).

## Start a PC from it

1. Plug in the stick, and the Genesis drive if you have it. Switch the PC on.
2. As it starts, press the key for its boot menu: F12, F10, F9, F11, F2 or Esc on most machines. Pick the USB stick.
3. The menu waits four seconds, then starts Firstlight.

It starts old PCs with a BIOS and new ones with UEFI. With Secure Boot on, as most PCs ship, it goes in through the same signed start Debian uses. A few PCs sold for Windows only (some Surface and Lenovo models among them) refuse every system but Windows until their setup screen allows the "Microsoft 3rd party UEFI CA", or Secure Boot is switched off there. A PC with 4 GB of memory runs the library and the maps. The assistant wants 8 GB for the 4B model and 24 GB for the 9B.

The menu also has:

| Entry | For |
|---|---|
| From memory | The whole system goes into memory, and the stick can come out to start the next PC |
| No WiFi of its own | The box never becomes a hotspot |
| Safe graphics | A screen that stays black after the menu |
| Serial line | Virtual machines and servers with no screen: the console runs on the serial port too |
| Setup screen | The PC's own firmware settings, on UEFI |

In a virtual machine (Proxmox, VirtualBox, QEMU, Hyper V), attach the image as a CD or a USB disk, attach the Genesis drive or a copy of it, and start. Proxmox's serial terminal works with the serial line entry.

## The console

Type a question and press Enter. Genesis searches its manuals and books, Firstlight opens the best few and finds the paragraphs that hold the question's words, and the assistant answers from those, naming its sources. When a short pocket guide is written for exactly the question, the assistant reads all of it. Tables are read a row at a time with their column names, and under an answer that gives an amount, a dose of bleach or of a medicine, the lines of the source that hold it are shown as the source writes them: go by those. A line that starts with a slash is a command:

| Command | Does |
|---|---|
| `/find words` | Search the books and manuals, with no assistant. Works on any machine, however small |
| `/read 2` | Read what an answer or a search found, on the screen: a page of a book, or a manual |
| `/phone` | The QR codes that join the box's WiFi and open Genesis on a phone |
| `/wifi` | The network. `/wifi on` makes the box a WiFi network of its own, `/wifi off` stops it, `/wifi join` joins one |
| `/model` | The assistants on the drive, and which one answers. The smallest is the quickest |
| `/new` | A new conversation |
| `/drive` | What is on the drive, how full it is, and what Genesis started |
| `/update` | With the box online: the newest Genesis for the drive, only the files that changed, then newer versions of what the drive carries if you say so |
| `/night` | Night vision: everything in red, so reading in the dark costs you no night sight |
| `/shell` | A shell on the machine. `exit` comes back |
| `/off`, `/restart` | Power off or start again. Genesis stops and the drive is let go first |

Ctrl C stops an answer. Up and Down bring back earlier lines and Tab finishes a command. A second screen with a root shell is on Ctrl Alt F2, for mending things by hand.

## The Genesis drive

Firstlight looks at every disk the PC sees, read only, for a folder named `vault` with a `.genesis` folder inside, at the top of the disk or one folder down. A drive made by `genesis fetch` and `genesis ready` is one. ext4, exFAT, NTFS and FAT32 drives are all read. Disks that are not Genesis are let go untouched, and anything locked with BitLocker or LUKS is passed over. Of several Genesis drives the one with the most books wins.

The drive's own Genesis program runs it, so a drive kept up to date on a Pi starts here exactly as it does there. A drive with a vault but no program runs on the copy of Genesis the stick carries. A drive filled for a Raspberry Pi only is unpacked for this PC on its first start, which takes a few minutes from a hard disk.

A drive that was not shut down cleanly may open read only: everything reads, but notes and downloads cannot be kept until a Pi or a Linux PC has checked it. Pull a drive out and Firstlight stops Genesis and waits for it to come back. Always power off with `/off`.

## No drive: the stick's own Genesis

Build the image with a vault inside it and the stick alone is a Genesis. Fill the vault on any Linux machine for the kind of PC it will start, then build:

```sh
genesis fetch --tier starter --also qwen35_2b --also ollama_runtime --platform linux-x64 --vault ~/pocket/vault
genesis ready --vault ~/pocket/vault
sudo bash boot/pc.sh --pocket ~/pocket/vault          # dist/firstlight-amd64-pocket.iso
```

The image grows by what the vault holds: about 8 GB with that one, for a 16 GB stick. Twenty seconds after the start with no drive, the stick's own Genesis starts. A Genesis drive plugged in later takes over, and Firstlight moves to it. What the stick's Genesis writes, notes among them, lasts until the PC is switched off.

## Phones

When the box has no network and has a WiFi card, it becomes a WiFi network named Genesis after twenty five seconds, and the console shows its password. Phones that join it are sent to Genesis by themselves. `/phone` draws the two QR codes on the screen: the first joins the WiFi, the second opens Genesis. On a network that already exists, `/wifi join` joins it and phones on it open Genesis from the second code.

## On a Raspberry Pi 5

On Raspberry Pi OS, one line makes the Pi start straight into the same console, with the drive found and Genesis started by itself:

```sh
sudo sh genesis/boot/install.sh            # from the top of the Genesis drive, or from a git clone
sudo sh genesis/boot/install.sh --uninstall   # gives the screen back to the usual login
```

The console takes the first screen. Over SSH, `firstlight console` opens the same console. On a Pi that starts the desktop, the console is on Ctrl Alt F1. `sudo apt install poppler-utils` lets the console read the manuals, which are PDF files, on the screen and answer from inside them.

## From another machine

`firstlight console --at http://192.168.1.50:8080` opens the console against a Genesis on another machine, and `firstlight ask "how do I purify water"` prints one answer and its sources, for scripts.

## Build it yourself

```sh
sudo apt install debootstrap squashfs-tools xorriso grub-pc-bin grub-common mtools dosfstools
sudo bash boot/pc.sh                      # dist/firstlight-amd64.iso, about ten minutes
sudo bash boot/pc.sh --pocket ~/vault     # with a Genesis inside
```

It is Debian 13 with its own kernel and firmware for the common WiFi cards, Python, NetworkManager for the hotspot and this repository in `/opt/genesis`. The start is Debian's signed shim and GRUB on UEFI, and GRUB on a BIOS. `tools/firstlight_check.py` starts an image in a virtual PC the way a person does and uses it: it picks the menu entry, waits for the drive to be found, asks a question, opens `/drive` and powers off from the console.

## How far it has been tried

* **Every change**, on GitHub: the image is built from scratch, then started in a virtual PC with an old BIOS, with UEFI and with Secure Boot on, each time as a USB stick beside a Genesis drive on a second USB disk and with no network at all. The drive is found, Genesis starts from it, a question is answered from the library with its sources, `/drive` shows the drive, and the machine powers off from the console.
* **By hand**, in a virtual PC with no hardware acceleration: the BIOS, UEFI and Secure Boot starts with the drive found, Genesis up and the library searched; the stick's own Genesis with no drive at all; and the console answering from the library on a PC, from the same drive.
* **Not yet**: a real PC, a real WiFi card making the hotspot, Ventoy, and a Raspberry Pi. Reports are welcome.

## Why not a system with no Linux at all

Systems that start straight into a language model with no operating system under them are a fine piece of work, and they fit in kilobytes. But all of Genesis rests on what Linux brings: drivers for every USB disk, NVMe drive, WiFi card and screen, the filesystems the drive is written in, a network for the phones, and the programs that read the books and run the models. Firstlight keeps Linux and makes it small, so the same drive works the same everywhere.
