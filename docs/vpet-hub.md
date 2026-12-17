# vPet Hub

Estado comprobado 2026-10-31: http://127.0.0.1:8765. El boton `Descargar paquete
piloto` descarga `firemon-pilot.vpetpack` al PC, validado en Chromium desktop y
movil. Contiene solo la definicion builtin; no crea otra mascota en Collection.
La incorporacion de un individuo y nuevos assets siguen pendientes. La reserva
de almacenamiento se conserva: en la placa conectada quedan 598016 bytes,
insuficientes para la reserva de instalacion del 10%. La transferencia se
rechaza con mensaje de espacio, sin borrar partida ni reducir el umbral.
Ver [evidencia](superpowers/reviews/2026-10-31-battery-deployment.md).

Primera entrega local aprobada: catalogo de la linea builtin, animaciones por
etapa/accion e importacion de definiciones JSON internas F1. Sin cuentas ni tienda.

Ampliacion 2026-10-24: [asistente Crear vPet](vpet-creator.md), con identidad,
cinco etapas, carga PNG, preview, recursos, revision y generacion de JSON/ZIP.
Permite descargar/reabrir borradores con PNG. Sigue sin publicar ni instalar.

Pruebas de la ampliacion: 19 de autor y 8 del Hub aprobadas; recorrido Chromium
desktop/mobile con exportacion y restauracion de borrador aprobado. Suite general
intentada, no certificada: fallo por ENOSPC (sin espacio temporal en el Mac).

```sh
.venv-platformio/bin/python scripts/hub_server.py --port 8765
```

Abrir http://127.0.0.1:8765. Requiere arte preparado en build-tdisplay
(`make build-tdisplay`). El servidor solo escucha loopback y expone rutas explicitas;
no sirve el repositorio, NVS ni respaldos. No hay telemetria ni servicios externos.
Reiniciar el servidor tras regenerar los assets: las previews tienen cache de sesion.

El importador acepta hasta 64 KiB y reutiliza PetDefinition. Rechaza JSON
duplicado y metadatos incompatibles; nunca extrae ZIP ni escribe archivos.
La validacion NO verifica arte adjunto, firma, autor/licencia, espacio disponible
ni integridad de un paquete distribuible. Una definicion valida no concede huevos
ni items. Las vistas previas corresponden solo al contenido builtin preparado.

Instalacion USB (2026-10-31, Tarea 2): validacion host de `vpetpack` v1 en
`scripts/package_validation.py` (hashes, perfil, firma piloto, presupuesto
staging+reserva). El Hub sirve `GET /api/vpetpack/pilot` y
`POST /api/vpetpack/validate`; el navegador envia el ZIP por Web Serial con
`HUB INSTALL BEGIN|CHUNK|COMMIT|ABORT`. El firmware escribe solo
`/staging/pack.bin` y `/packages/<id>/<ver>/pack.bin` + `active.json`.
No toca NVS, coleccion ni inventario. `HUB STATUS` sigue siendo consult-only
de capacidad. `HUB BACKUP` y demas verbos siguen `UNSUPPORTED`.
Activacion en placa fisica no queda certificada solo por las pruebas host.

Archivos: scripts/hub_server.py (adaptador host), web/hub (cliente),
tests/test_hub_server.py (contrato). No se cambia el motor portable.

Pruebas: `.venv-platformio/bin/python -m pytest -q tests/test_hub_server.py`.
`tests/hub_browser.cjs` requiere Playwright/Chromium y el servidor local activo;
ejecutar con `node tests/hub_browser.cjs` donde Playwright sea resoluble.
Las capturas desktop/mobile quedan en out/, no se publican.

Verificacion 2026-10-23: 8 pruebas Hub y 34 F1 pasan; suite general del arbol
local: 1718 aprobadas en 277.69 s, con advertencias existentes Pillow/pytest.
Pruebas Chromium a 1280px y 390px aprobadas: etapas, canvas visible,
importacion valida/invalida, limites HTTP, rutas restringidas y USB deshabilitado.
