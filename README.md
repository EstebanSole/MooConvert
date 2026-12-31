# MooConvert

[![downloads](https://img.shields.io/github/downloads/EstebanSole/MooConvert/total?style=flat-square&label=downloads&color=B5172F)](https://github.com/EstebanSole/MooConvert/releases/latest)
[![version](https://img.shields.io/github/v/release/EstebanSole/MooConvert?style=flat-square&label=version&color=C9A24B)](https://github.com/EstebanSole/MooConvert/releases/latest)
[![status](https://img.shields.io/badge/status-work%20in%20progress-orange?style=flat-square)](https://github.com/EstebanSole/MooConvert/issues)
[![platform: Windows x64](https://img.shields.io/badge/platform-Windows%20x64-6B6E76?style=flat-square)](https://github.com/EstebanSole/MooConvert/releases/latest)
[![GTA VI 1.0.2.1](https://img.shields.io/badge/GTA%20VI-1.0.2.1-6B6E76?style=flat-square)](#download)
[![License: free to use](https://img.shields.io/badge/license-free%20to%20use-6B6E76?style=flat-square)](LICENSE)
[![Stars](https://img.shields.io/github/stars/EstebanSole/MooConvert?style=flat-square&label=stars&color=6B6E76)](https://github.com/EstebanSole/MooConvert/stargazers)
![languages: English · Español · Português · Français · Deutsch](https://img.shields.io/badge/languages-English%20%C2%B7%20Espa%C3%B1ol%20%C2%B7%20Portugu%C3%AAs%20%C2%B7%20Fran%C3%A7ais%20%C2%B7%20Deutsch-121214?style=flat-square)

[Español](README.es.md)

Converts **FiveM (GTA V)** cars for use on a **VI:MP (GTA VI)** server. Drop in a car or a whole pack and get a resource ready for your server.

> 🚧 **Work in progress.** MooConvert is still being built and more features are on the way. Things may change or fail between versions. [Ideas and bug reports are welcome](../../issues).
>
> **Being worked on now**, not in the program yet:
> - 👕 Clothing conversion
> - 🗺️ Map conversion
> - ➕ And more

> **Experimental.** Conversions pass their checks, but look at every car in the game. Back up your server first.

![MooConvert start window: drop your cars here](images/start.png)

## Download

Get `MooConvert.exe` from [Releases](../../releases/latest). There is nothing to install. Put it in its own folder: it keeps your cars next to it, in `MooConvert-archivos`.

The program is not signed, so Windows may warn you when you open it. You can also [build it yourself](#build).

**You need:**
- 64-bit Windows.
- Your own copy of GTA VI, version **1.0.2.1**. MooConvert reads reference data from it and does not include or share game files.
- A VI:MP server.

## Use

1. **Drop** a car or pack folder on the window. ZIP, RAR, 7z and unencrypted `dlc.rpf` files also work.
2. Press **Convert**. Each car takes about half a minute, three at a time.
3. Close VI:MP and press **Add to my server**. This copies the `mooconvert` resource and enables it in `server.cfg`, keeping a copy of the previous file.

If the game or server is not found, choose its folder in **Settings**. Each model is its FiveM name plus `_gta5`: `r820` becomes `r820_gta5`. Change the language at the top right.

![Car list while converting](images/cars.png)

Click a car to rename it, choose its wheels (its own or from the game) or pick the GTA VI car it drives like:

![Choosing how the car drives](images/handling.png)

![Settings](images/settings.png)

Tuning parts are not listed as cars: they are in a drop-down under their car and do not count towards the limit.

**View and optimize**, under each car, shows it drawn and lets you make its textures 25, 50 or 75% lighter, for that car or for all of them. Uncompressed textures are compressed first, which hardly shows; only if that is not enough do the largest ones lose resolution. With three test cars, the resource went from 607 MB to 475, 387 and 298.

In the same place, **From afar: lighter** makes the car use fewer triangles beyond about 15 m and, further away, smaller textures. Up close nothing changes. Many GTA V cars bring only the full mesh, and the game draws all of it at any distance. With 40 cars in view on a test PC, it went from 18-20 FPS to 27-28, with the game capped at 30. The four cars in that test weighed 24% to 36% less.

On start it asks GitHub whether there is a new version and, if so, says it at the top. It downloads nothing and sends nothing about your cars, and you can turn it off in **Settings**. It uses the internet for nothing else.

**VI:MP 0.3.9** does not load new cars; this is fixed from beta 0.3.10. To see them on your own PC, join your server once, leave, close the game and press **Settings > Prepare my PC**. Other players on 0.3.9 will not see them.

## Limits

- 23 cars at most: according to the converter, GTA VI crashes on startup with more.
- A car can take 100 MB or more, and every player downloads it.
- Original handling, tuning parts and custom sounds are not converted. Each car drives like a GTA VI car you choose.
- Original wheels have not been tested in the game and can double the size.
- Cars encrypted by their author (FiveM Asset Escrow) cannot be converted, and there are no plans to try.
- A server can only have one vehicle list (`lights_and_vehicleinfo.zmt`).

**Cars belong to their authors.** Only convert and publish what their licence allows.

## Build

With Rust, Visual Studio Build Tools (C++), Git and Python 3.10 or later:

```powershell
pwsh -File construir.ps1
```

It downloads Vehicle Workshop 0.1.7, applies `motor/texturas.patch` (lighter textures), `motor/niveles.patch` (no missing body in the distance), `motor/ventanillas.patch` (lowered windows stay inside the door) and `motor/lejos.patch` (lighter from afar), compiles it and leaves the program in `obra/dist/MooConvert.exe`.

| File | What it is |
|---|---|
| `mooconvert.pyw` | The window |
| `textos.py` | All texts, in every language |
| `nucleo.py` | Everything else: adding cars, converting, building the resource and installing it |
| `importar/` | The folder and archive reader (Rust) |
| `motor/bases.json` | The GTA VI cars you can choose for the handling |

## Credits

The conversion engine is [Vehicle Workshop](https://github.com/joe85/vehicle-workshop) by Joe Jungmann (0BSD). Car names come from [gta6-hash-database](https://github.com/NotHGM/gta6-hash-database) (MIT). The window uses [Qt for Python](https://doc.qt.io/qtforpython/) (LGPLv3) and the [Outfit](https://github.com/Outfitio/Outfit-Fonts) typeface (OFL). See [third-party licences](LICENCIAS-DE-TERCEROS.txt).

**Licence:** free to use, but you may not modify it or re-upload it elsewhere. The source is public so that anyone can review it. See [LICENSE](LICENSE).

Not affiliated with Rockstar Games, Take-Two, Cfx.re or VI:MP.
