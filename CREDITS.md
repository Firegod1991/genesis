# Credits

Genesis is a catalog and a set of tools. Everything it carries was made by other people. Thank them, and support them while the internet still works.

## Projects that shaped it

* [Project NOMAD](https://github.com/Crosstalk-Solutions/project-nomad) by Crosstalk Solutions: the model for an offline knowledge and AI server with a command center.
* [Offgrid Tools](https://github.com/psyb0t/offgrid-tools) by psyb0t: the idea of carrying apps, operating system images and saved container images along with the knowledge.
* [EmComm Tools OS Community](https://github.com/thetechprepper/emcomm-tools-os-community) by The Tech Prepper: the reference for what a field radio station needs.
* [Doomsday Cyberdeck](https://github.com/EzioDEVio/Doomsday-Cyberdeck) by EzioDEVio: the field hardware layout.
* [Internet in a Box](https://internet-in-a-box.org): two decades of proving that offline libraries change lives.
* [NIGHTRUN](https://github.com/hardrave/NIGHTRUN) by hardrave, and BMASS by Balaji Bikshani: starting a machine straight into a local model, the idea Firstlight takes for all of Genesis.

No code or text from these projects is included here.

## Sources of content

* [Kiwix](https://kiwix.org) and [openZIM](https://openzim.org) package Wikipedia and thousands of other sites for offline use.
* [Wikimedia](https://wikimediafoundation.org) projects, under Creative Commons licenses.
* [eBible.org](https://ebible.org) gathers and shares Bible translations in more than a thousand languages.
* [Theographic Bible Metadata](https://github.com/robertrouse/theographic-bible-metadata) by Robert Rouse of Viz.Bible links the people, places and events of the Bible verse by verse, under CC BY-SA 4.0.
* [How to Live Better](https://github.com/eternity4719/HowToLiveBetter) by eternity4719 and contributors, under CC BY 4.0, in the English translation kept by [dlgrv](https://github.com/dlgrv/HowToLiveBetter).
* [HowToCook](https://github.com/Anduin2017/HowToCook) by Anduin Xue and contributors, in the public domain, and the [chinese-poetry](https://github.com/chinese-poetry/chinese-poetry) contributors, under MIT.
* [Wireless Networking in the Developing World](https://wndw.net) by its authors, under CC BY-SA 3.0.
* [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors made the map of the world, under the Open Database License. [Geofabrik](https://www.geofabrik.de) publishes the regional extracts. [Protomaps](https://protomaps.com) builds the planet into one file.
* [Project Gutenberg](https://www.gutenberg.org), [iFixit](https://www.ifixit.com), [Khan Academy](https://www.khanacademy.org), [Stack Exchange](https://stackexchange.com) contributors, [DevDocs](https://devdocs.io) and [freeCodeCamp](https://www.freecodecamp.org).
* The World Resources Institute for the Global Power Plant Database (CC BY 4.0).
* US government publishers: the Army Publishing Directorate, FEMA, EPA, FAA, FCC, NIH, CDC and USDA.
* [CelesTrak](https://celestrak.org) for satellite orbits and EiBi for shortwave schedules.

## Software Genesis runs or ships

Kiwix, Ollama, Open WebUI, LibreTranslate, CyberChef, IT Tools, FlatNotes, Stirling PDF, Homebox, Kolibri, Calibre Web, Jellyfin, DevDocs, code-server, Gitea, Ergo, The Lounge, Mumble, Meshtastic, MeshCore, Reticulum, OpenWebRX+, readsb, tar1090, AIS-catcher, Valhalla, File Browser, osmium, and every project listed in the [catalog](docs/CATALOG.md).

The dashboard includes [MapLibre GL JS](https://maplibre.org) (BSD 3 Clause), [PMTiles](https://github.com/protomaps/PMTiles) (BSD 3 Clause), map styles generated with [Protomaps basemaps](https://github.com/protomaps/basemaps) (BSD 3 Clause) and the [Overpass](https://overpassfont.org) typeface (SIL Open Font License). Their license texts are in `dashboard/static/vendor/`.

The QR code a phone's camera opens Genesis with is drawn by Project Nayuki's [QR Code generator library](https://www.nayuki.io/page/qr-code-generator-library) (MIT), carried as `genesis/qrcodegen.py` with its license at the top. The Windows download carries the embeddable [Python](https://www.python.org) from python.org, under the Python Software Foundation License, whose text is in its `python` folder.

Firstlight is built from [Debian](https://www.debian.org): its Linux kernel and firmware, its tools for starting a live system, GRUB, and the shim signed for Secure Boot, with [NetworkManager](https://networkmanager.dev) for the WiFi and [Poppler](https://poppler.freedesktop.org) to read the manuals on the screen. Each keeps its own license, listed in the image under `/usr/share/doc`.
