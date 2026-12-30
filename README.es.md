# MooConvert

[![descargas](https://img.shields.io/github/downloads/EstebanSole/MooConvert/MooConvert.exe?style=flat-square&label=descargas&color=B5172F)](https://github.com/EstebanSole/MooConvert/releases/latest)
[![versión](https://img.shields.io/github/v/release/EstebanSole/MooConvert?style=flat-square&label=versi%C3%B3n&color=C9A24B)](https://github.com/EstebanSole/MooConvert/releases/latest)
[![estado](https://img.shields.io/badge/estado-en%20construcci%C3%B3n-orange?style=flat-square)](../../issues)
[![plataforma: Windows x64](https://img.shields.io/badge/plataforma-Windows%20x64-6B6E76?style=flat-square)](https://github.com/EstebanSole/MooConvert/releases/latest)
[![GTA VI 1.0.2.1](https://img.shields.io/badge/GTA%20VI-1.0.2.1-6B6E76?style=flat-square)](#descargar)
[![Licencia: uso gratuito](https://img.shields.io/badge/licencia-uso%20gratuito-6B6E76?style=flat-square)](LICENSE)
[![Estrellas](https://img.shields.io/github/stars/EstebanSole/MooConvert?style=flat-square&label=estrellas&color=6B6E76)](https://github.com/EstebanSole/MooConvert/stargazers)
![idiomas: English · Español · Português · Français · Deutsch](https://img.shields.io/badge/idiomas-English%20%C2%B7%20Espa%C3%B1ol%20%C2%B7%20Portugu%C3%AAs%20%C2%B7%20Fran%C3%A7ais%20%C2%B7%20Deutsch-121214?style=flat-square)

[English](README.md)

Convierte coches de **FiveM (GTA V)** para usarlos en un servidor de **VI:MP (GTA VI)**. Metes la carpeta de un coche o de un pack entero y sale un recurso listo para el servidor.

> 🚧 **En construcción.** MooConvert todavía se está haciendo y vendrán más funciones. Puede haber cambios o fallos entre versiones. [Las ideas y los avisos de errores son bienvenidos](../../issues).
>
> **Ahora mismo estoy con**, todavía no está en el programa:
> - 👕 Conversión de ropa
> - 🗺️ Conversión de mapas
> - ➕ Y más cosas

> **Experimental.** Las conversiones pasan sus comprobaciones, pero cada coche hay que verlo en el juego. Haz copia de tu servidor antes de usarlo.

![Ventana de MooConvert](images/cars-es.png)

## Descargar

En [Releases](../../releases/latest), el archivo `MooConvert.exe`. No hay que instalar nada. Ponlo en una carpeta propia: guarda los coches a su lado, en `MooConvert-archivos`.

El programa no está firmado, así que Windows puede avisar al abrirlo. Si prefieres no fiarte del `.exe`, puedes [construirlo tú](#construirlo).

**Hace falta:**
- Windows de 64 bits.
- Tu copia de GTA VI, versión **1.0.2.1**: el programa lee de ella los datos de referencia. No incluye ni reparte archivos del juego.
- Un servidor de VI:MP.

## Uso

1. **Suelta en la ventana** la carpeta del coche o del pack, tal como viene para FiveM. También ZIP, RAR, 7z y `dlc.rpf` sin cifrar.
2. **Convertir**: alrededor de medio minuto por coche, tres a la vez. Lo ya convertido no se repite.
3. **Poner en mi servidor**, con VI:MP cerrado: copia el recurso `mooconvert` y lo activa en `server.cfg` (deja una copia del anterior).

Si no encuentra el juego o el servidor, elígelos en **Ajustes**. El modelo de cada coche es su nombre de FiveM acabado en `_gta5`: `r820` pasa a ser `r820_gta5`.

Las piezas de tuning de un coche no salen como coches: van en un desplegable debajo del suyo y no cuentan para el límite.

**Ver y optimizar**, debajo de cada coche, lo enseña dibujado y deja aligerar sus texturas un 25, 50 o 75 %, para ese coche o para todos. Primero comprime las que vienen sin comprimir, que casi no se nota, y solo si no basta baja la resolución de las más grandes. En tres coches de prueba, el recurso pasó de 607 MB a 475, 387 y 298.

Ahí mismo, **De lejos: más ligero** hace que, a partir de unos 15 m, el coche use menos triángulos y, más lejos, texturas más pequeñas. De cerca no cambia. Muchos coches de GTA V solo traen la malla completa y el juego la dibuja entera a cualquier distancia. Con 40 coches a la vista en un PC de prueba, se pasó de 18-20 FPS a 27-28, con el juego limitado a 30. Los cuatro coches de esa prueba pesaron entre un 24 % y un 36 % menos.

De cada coche se puede cambiar el nombre, las llantas (suyas o del juego) y a qué coche de GTA VI se parece al conducir: pulsa encima.

El idioma se cambia arriba a la derecha: español, inglés, portugués, francés y alemán.

Al abrirse, pregunta a GitHub si hay una versión nueva y, si la hay, lo dice arriba. No descarga nada ni envía nada de tus coches, y se apaga en **Ajustes**. Es lo único para lo que usa internet.

### Con VI:MP 0.3.9

Esa versión pierde la carpeta de los coches nuevos al descargarlos y no los carga. Está arreglado desde la beta 0.3.10. Mientras tanto, para verlos **en tu PC**: entra una vez al servidor, sal, cierra el juego y pulsa **Ajustes > Preparar mi PC**. Hay que repetirlo cuando cambien los coches. Los demás jugadores no los verán con la 0.3.9.

## Límites

- 23 coches como mucho: según el conversor, con más GTA VI se cierra al arrancar.
- Cada coche puede ocupar 100 MB o más, y cada jugador los descarga al entrar.
- La conducción original no pasa: VI:MP no reparte ese archivo, así que cada coche usa la de uno de GTA VI.
- Tampoco pasan las piezas de tuning ni el sonido propio.
- Las llantas propias no están probadas en el juego, y pueden doblar el peso.
- Los coches cifrados por su autor (FiveM Asset Escrow) no se pueden convertir, ni se intentará.
- Solo puede haber una lista de vehículos en el servidor (`lights_and_vehicleinfo.zmt`): mete todos los coches aquí y no la mezcles con otro recurso que traiga la suya.

**Los coches son de sus autores.** Convierte y publica solo los que su licencia te permita.

## Construirlo

Con Rust, Visual Studio Build Tools (C++), Git y Python 3.10 o posterior:

```powershell
pwsh -File construir.ps1
```

Descarga Vehicle Workshop 0.1.7, le aplica `motor/texturas.patch` (aligerar texturas), `motor/niveles.patch` (que a lo lejos no falte la carrocería), `motor/ventanillas.patch` (que al bajar no se salgan de la puerta) y `motor/lejos.patch` (aligerar de lejos), lo compila y deja el programa en `obra/dist/MooConvert.exe`.

| Archivo | Qué es |
|---|---|
| `mooconvert.pyw` | La ventana |
| `textos.py` | Los textos en todos los idiomas |
| `nucleo.py` | Todo lo demás: meter coches, convertir, montar el recurso y ponerlo en el servidor |
| `importar/` | El lector de carpetas y comprimidos (Rust) |
| `motor/bases.json` | Los coches de GTA VI que se pueden elegir para la conducción |

## Créditos

- El motor de conversión es [Vehicle Workshop](https://github.com/joe85/vehicle-workshop), de Joe Jungmann (0BSD). `importar/` es una adaptación de su lector.
- Los nombres de los coches son de [gta6-hash-database](https://github.com/NotHGM/gta6-hash-database), de NotHGM (MIT).
- La ventana usa [Qt para Python](https://doc.qt.io/qtforpython/) (LGPLv3) y la tipografía [Outfit](https://github.com/Outfitio/Outfit-Fonts) (OFL).
- El resto, en [LICENCIAS-DE-TERCEROS.txt](LICENCIAS-DE-TERCEROS.txt).

**Licencia:** puedes usarlo gratis, pero no modificarlo ni volver a subirlo a otro sitio. El código está a la vista para que cualquiera pueda revisarlo. Los detalles, en [LICENSE](LICENSE).

No tiene relación con Rockstar Games, Take-Two, Cfx.re ni VI:MP.
