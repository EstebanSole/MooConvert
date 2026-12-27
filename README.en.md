# MooConvert

[Español](README.md)

Converts **FiveM (GTA V)** cars for use on a **VI:MP (GTA VI)** server. Drop in a car or a whole pack and get a resource ready for your server.

> **Experimental.** Conversions pass their checks, but look at every car in the game. Back up your server first.

![MooConvert window](captura.png)

## Download

Get `MooConvert.exe` from [Releases](../../releases/latest). There is nothing to install. Put it in its own folder: it keeps your cars next to it, in `MooConvert-archivos`.

The program is not signed, so Windows may warn you when you open it. You can also build it yourself with `construir.ps1` (Rust, Visual Studio Build Tools for C++ and Python 3.10 or later).

**You need:**
- 64-bit Windows.
- Your own copy of GTA VI, version **1.0.2.1**. MooConvert reads reference data from it and does not include or share game files.
- A VI:MP server.

## Use

1. **Drop** a car or pack folder on the window. ZIP, RAR, 7z and unencrypted `dlc.rpf` files also work.
2. Press **Convert**. Each car takes about half a minute, three at a time.
3. Close VI:MP and press **Add to my server**. This copies the `mooconvert` resource and enables it in `server.cfg`, keeping a copy of the previous file.

If the game or server is not found, choose its folder in **Settings**. Each model is its FiveM name plus `_gta5`: `r820` becomes `r820_gta5`. Change the language at the top right.

**VI:MP 0.3.9** does not load new cars; this is fixed from beta 0.3.10. To see them on your own PC, join your server once, leave, close the game and press **Settings > Prepare my PC**. Other players on 0.3.9 will not see them.

## Limits

- 23 cars at most: according to the converter, GTA VI crashes on startup with more.
- A car can take 100 MB or more, and every player downloads it.
- Original handling, tuning parts and custom sounds are not converted. Each car drives like a GTA VI car you choose.
- Original wheels have not been tested in the game and can double the size.
- Cars encrypted by their author (FiveM Asset Escrow) cannot be converted, and there are no plans to try.
- A server can only have one vehicle list (`lights_and_vehicleinfo.zmt`).

**Cars belong to their authors.** Only convert and publish what their licence allows.

## Credits

The conversion engine is [Vehicle Workshop](https://github.com/joe85/vehicle-workshop) by Joe Jungmann (0BSD). Car names come from [gta6-hash-database](https://github.com/NotHGM/gta6-hash-database) (MIT). See [third-party licences](LICENCIAS-DE-TERCEROS.txt).

**Licence:** free to use, but you may not modify it or re-upload it elsewhere. The source is public so that anyone can review it. See [LICENSE](LICENSE).

Not affiliated with Rockstar Games, Take-Two, Cfx.re or VI:MP.
