# Pruebas en hardware

Creality K2 Pro, firmware 1.1.8.9, OrcaSlicer 2.5.3 (flatpak, Linux). Actualizar al probar.

Leyenda: ✅ funciona · ❌ falla · ⏳ pendiente

| Qué | Estado | Notas |
|---|---|---|
| Macro cargado en Klipper | ✅ | 2026-12-12, sin ejecutarlo |
| Plugin instalado en Orca | ✅ | 2026-12-12, v0.1.0: exportó el radius gauge con 6 cambios |
| Cambio que no purga por el conducto | ✅ | 2026-12-12, macro v0.1.1: 2 cambios (verde→negro y negro→verde), menos de 1 minuto cada uno |
| Cambio sin corte adelantado (`STAY_IN_CHUTE`) | ❌ | 2026-12-12, macro v0.1.1: el cambio salió bien, pero `BOX_MATERIAL_FLUSH LEN=2.67 TEMP=220.0` detuvo Klipper. Corregido en v0.1.2, sin probar |
| Purga por el conducto | ⏳ | v0.1.2 |
| Cambio con corte adelantado | ⏳ | el caso de dos cubos con torre |
| Purga de varios pulsos de 45 mm | ⏳ | que no se trabe el conducto |
| Color limpio con multiplicador 1 | ⏳ | |
| Termina la impresión sin pausarse por el sensor de filamento | ⏳ | |
| Pausa y reanudar después de un cambio | ⏳ | |
| Retracción antes del corte | ⏳ | apagada por defecto |
