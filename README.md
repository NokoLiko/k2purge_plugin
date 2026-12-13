# k2purge_plugin

Plugin de **OrcaSlicer** para que la **Creality K2 Pro con CFS** gaste menos filamento en cada
cambio de color.

En la K2 el firmware decide cuánto purga por el conducto: como mínimo unos 150 mm por cambio,
aunque la torre ya haya limpiado el nozzle. Con este plugin la cantidad sale de la tabla de purga de
Orca, descuenta lo que se purga en la torre y, si puede, corta antes para gastar el filamento que
queda en el hotend dentro del relleno o la torre.

> **Versión de prueba.** El gcode está verificado en la PC; todavía falta probarlo imprimiendo. Ver
> [TESTING.md](TESTING.md).

Basado en [ChromaSave](https://github.com/deathstroke-co/ChromaSave), de Luis Miguel Lara
(deathstroke-co). El cálculo y el macro son suyos. Proyecto sin relación con Creality, OrcaSlicer ni
ChromaSave.

## Qué cambia respecto de ChromaSave v1.2.3

- **El cambio de filamento espera en el conducto.** El macro original se queda en el cortador, encima
  de la cama, mientras el CFS retrae y carga.
- **Purga con una extrusión común**, no con `BOX_MATERIAL_FLUSH`. Ese comando solo acepta enteros: con
  decimales detiene Klipper en plena impresión.
- **Deja el sensor de filamento como estaba.** El original lo enciende siempre, y la descarga del final de
  la impresión puede tomarse como falta de filamento.
- **Limpia el nozzle** antes de volver a la pieza después de un corte adelantado.
- **Verifica el resultado:** cada cambio tiene que quedar como un corte y una purga, en el mismo orden.
  Si algo no cierra, Orca muestra el error y no exporta el archivo.
- **Solo toca gcode de K2.** Con otra impresora o un solo filamento no hace nada.
- Valores iniciales de la K2 (76,1 mm del cortador al nozzle).

## Instalación

**1. Macro en la impresora.** Copiá [`klipper/SmartPurge_K2.cfg`](klipper/SmartPurge_K2.cfg) a la carpeta
de configuración, agregá esta línea a `printer.cfg` y reiniciá Klipper:

```ini
[include SmartPurge_K2.cfg]
```

Los updates de Creality pueden borrar el archivo. Si eso pasa, Klipper no arranca hasta reponerlo o
sacar la línea.

**2. Plugin en Orca** (2.5 o posterior). Descargá `k2purge_plugin-<versión>-py3-none-any.whl` de
*Releases*. En Orca: **Plugins** → **Install local plugin**, y activalo.

**3. Perfil de proceso.** En **Others → Slicing Pipeline Plugin** agregá **K2 Purge**. Conviene usar un
perfil aparte hasta confiar en el resultado.

## Uso

- **Los slots son fijos:** filamento 1 = slot A, 2 = B, 3 = C, 4 = D. No usa la asignación de la
  pantalla. Al exportar, Orca avisa qué slot espera para cada filamento.
- **Prime tower** activada.
- **Multiplicador de purga en 1** para empezar, y bajarlo de a poco. Con 0.3 casi todo queda en la torre
  y los colores se pueden mezclar.
- **La vista previa de Orca no muestra los cambios.** Se aplican al exportar o enviar.

Sin Orca, para revisar un archivo: `uv run python -m k2purge_plugin archivo.gcode`.

## Desarrollo

```sh
uv run pytest
uv build      # deja el .whl en dist/
```

| Archivo | Qué es |
|---|---|
| `src/k2purge_plugin/core_engine.py`, `colors.py` | motor de ChromaSave, casi sin cambios |
| `src/k2purge_plugin/process.py` | lectura de los ajustes y verificaciones |
| `src/k2purge_plugin/plugin.py` | lado de OrcaSlicer |
| `src/k2purge_plugin/config_ui.html` | página de configuración |
| `klipper/SmartPurge_K2.cfg` | macro de la impresora |

**Publicar una versión:** subir el número en `pyproject.toml` y `_version.py`, y crear un release `vX.Y.Z`.
El workflow corre los tests y adjunta el wheel y el macro. Con la variable `ORCA_CLOUD=true` también
publica en Orca Cloud.

**Traer cambios de ChromaSave:** la rama `upstream` tiene sus archivos sin modificar.
`tools/update_upstream.sh <tag>` la actualiza; después se revisa y se hace `git merge upstream` en `main`.

## Licencia

[AGPL-3.0-or-later](LICENSE), la misma de ChromaSave. Copyright (C) 2026 Luis Miguel Lara
(deathstroke-co) por el código original y Nicolas Stirnemann por los cambios.
