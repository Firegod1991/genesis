# How Genesis stays current

Genesis separates two things: knowing what the newest version of something is, and having it on your drive.

## Genesis itself

A copy of Genesis from the downloads page keeps itself up to date. Every release puts `genesis-files.json` on the releases page beside the downloads: the size and SHA 256 of every file of the program. When the box is online, the dashboard compares that list with the copy it runs from, and the home page says when an update is ready.

On **Get more**, **Update Genesis** brings down only the files that changed, from GitHub at exactly the commit the release was built from. Each one is checked against the list before anything is replaced, so an update cut off half way leaves Genesis as it was. Files the release no longer has are taken away, but only ones an earlier list named: nothing a person put beside the program is touched, and neither are the vault and the Python a Windows download carries. A copy is never taken back to an older release. Then the dashboard starts again with the new version, and the page comes back by itself.

The same card offers newer versions of the books, maps and programs the drive carries. **Bring the newer versions** brings them the way Get more brings anything, each file checked as it lands.

Only someone at the box itself can start an update; a phone on the hotspot sees it come down. `genesis update` does the same from a terminal, and `genesis update --check` says what it would bring and changes nothing. A git clone updates with git. On a Firstlight stick, `/update` in the console does both. A copy whose folder has no `genesis-files.json` came from before updates did: download it one last time, and from then on it updates itself.

## The catalog

`catalog/packs/*.json` is written by people. Each line names a thing to track and where its newest version can be discovered. It never contains a version number.

`catalog/lock/*.json` is written by the machine. `genesis refresh` visits every source and records the exact newest download: URL, size, checksum, version and date.

| Source type | How the newest version is found |
|---|---|
| `kiwix`, `kiwix_rule` | The Kiwix library catalog. Rules pull in whole families, such as every DevDocs book or Wikipedia in every language, so new books appear with no edit here |
| `ebible` | The eBible.org translation list, limited to translations it is allowed to share |
| `github` | The newest release of a repository, matched to each platform. A file the newest release lacks comes from the release before it, and the report says so |
| `gitee` | The newest release of a repository on Gitee, matched to each platform the same way. Gitee answers this with no account |
| `github_branch` | The newest commit on a branch, for data kept in a repository that never cuts a release. The download names the commit, so a locked version cannot change |
| `checksum_file`, `ubuntu`, `openwrt` | The checksum list a distribution publishes beside its images |
| `toolchain` | The official release feed of each language |
| `tails`, `alpine`, `fedora`, `rpi_imager`, `fdroid` | That project's own release feed |
| `sourceforge` | The newest upload in a project folder, or the download the project marks as its default |
| `redirect` | A publisher's "download the latest" link, followed to the versioned folder it points at |
| `protomaps` | The newest daily planet map build |
| `ollama`, `docker` | The model and image registries, which give a digest that proves the item exists |
| `static`, `http_index` | A fixed address or a plain file listing |

## Every month on GitHub

`.github/workflows/refresh.yml` runs at 06:17 UTC on the first of each month, on demand, and whenever a pack changes. It:

1. runs `genesis refresh` against the live sources
2. commits the new lock files, `docs/CATALOG.md` and `reports/latest.md`
3. publishes a release named for the month, with the list of what changed

A source that is down or has changed shape does not break the run. Its line keeps the last known good version, is marked stale, and is listed under Failed in the report so someone can fix the pattern.

GitHub pauses scheduled workflows in repositories with no activity for 60 days. The monthly commit normally counts as activity. If the schedule ever stops, open the Actions tab and enable it again.

## Every month on your box

```sh
genesis timer        # installs a systemd timer: monthly, with a random delay, catches up after downtime
genesis update       # the same thing, right now
```

`genesis update` brings the newest Genesis first (only the files that changed, or git pull in a clone), which carries the newest catalog, then fetches whatever changed for the tier, languages and packs you chose, verifies it, removes the superseded files, pulls newer service images and restarts the library so new books show up. With no connection it leaves everything exactly as it is.

A drive can carry items its tier does not include: `genesis fetch --tier ark --also planet_basemap` adds the whole planet map to an ark drive. The choice is remembered, so every later `genesis update` keeps that item current too.

Downloads run several at once (`--jobs`, 4 unless you say otherwise). While items from other places wait, no single source gets more than half the slots, so one slow mirror cannot hold up everything else. An item bigger than an even share of the whole run decides when the run ends, so it starts first.

Kiwix files come from the quickest mirrors that carry them. A brand new file that the publisher's own address cannot find yet is asked for from each mirror on its list. With `aria2` installed (`sudo apt install aria2`, and the installer adds it), a file of 20 GB or more comes from several mirrors at once: on a 220 GB library that measured 19 MB a second against 3 from the best single mirror. An interrupted download of that kind is continued by aria2 from its own record of the pieces it has. Nothing changes without aria2, and every file is checked against the publisher's checksum however it arrived.

Publishers reorganize. When several volumes are folded into one (Project Gutenberg did it with four shelves of its English library in November 2026), the refresh drops the old volumes from the catalog and the combined volume records which ones it replaces. A drive that holds the old volumes keeps them until the combined one is downloaded and checked, then removes them. Nothing else is ever removed because a publisher stopped listing it. A partial download of a file the catalog no longer lists can never be finished, so the next fetch clears it away.

## Where the models go

Models live inside the vault, in `models/ollama`, so the drive carries them like everything else. `genesis fetch` puts them there in one of three ways:

* While the stack is up (`genesis up ai`), its own Ollama does the pulling.
* Otherwise, if Ollama is installed on the machine doing the fetch, Genesis starts it for the length of the fetch with the vault as its store. Nothing lands in your own model library, and a drive filled on a laptop carries its models to the Raspberry Pi it is for.
* With neither, models are skipped and the next fetch picks them up.

`GENESIS_OLLAMA=host:port` pulls through another server instead, wherever that one keeps its models. To run the vault's models with no Docker, start Ollama with `OLLAMA_MODELS` set to `models/ollama/models` inside the vault.

## Checking and sealing

```sh
genesis status       # current, outdated and missing, per pack
genesis verify       # re hash installed files against the catalog
genesis seal         # write an offline restore kit into the vault
genesis verify --sealed   # prove the whole drive against that kit, on any machine
```

A sealed vault contains the service images (`docker save`), a git bundle of this repository and a manifest with the SHA 256 of every file. `restore/RESTORE.txt` on the drive explains how to bring up a new machine from it. After copying a vault to another drive, `genesis verify --sealed` on the copy shows that every file arrived whole. Seal again after an update, because an update replaces files.

## Adding or fixing a line

1. Edit a file in `catalog/packs/`.
2. Run `genesis lint`, then `genesis refresh --pack <name>` and read the output.
3. Open a pull request. The refresh workflow validates it against the live source.
