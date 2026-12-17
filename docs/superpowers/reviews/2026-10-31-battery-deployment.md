# Bateria Y Hub: Correccion Y Despliegue Del 2026-10-31

## Correcciones

Los recorridos antiguos de prueba buscaban Collection en Options, omitian
PetMenu al abrir Evolution, avanzaban hasta BACK en lugar de PAUSE y saltaban
la seleccion automatica del segundo progenitor. Se actualizaron a los menus
aprobados manteniendo las aserciones de guardado, pausa, aprendizaje y crianza.
No se cambiaron reglas del juego para hacer pasar esas pruebas.

El Hub tiene un boton `Descargar paquete piloto`, comprobado mediante descarga
real de navegador. El fichero `firemon-pilot.vpetpack` contiene el piloto de
definicion builtin. No incluye una nueva linea de assets ni crea un individuo
en Collection. La transferencia USB sigue sujeta al presupuesto de reserva;
no se reduce esa reserva para permitir una prueba.

## Verificacion Local

- `make verify-local`: aprobado, 630 pruebas Python y dos recorridos Chromium.
  `out/local-verification/20261101T004242Z-00e06d66/report.json`.
- `make verify-local-full`: aprobado, 2270 pruebas Python, 185 nativas, assets,
  compilacion ESP32 y dos recorridos Chromium. Fuentes estables durante la
  ejecucion: `out/local-verification/20261101T004051Z-2e711d0a/report.json`.
- Chromium desktop/movil: descarga con nombre correcto, cinco etapas, canvas
  visible, importacion valida/invalida y ausencia de errores JS/overflow.
  `out/hub-1280.png` y `out/hub-390.png`.

## Placa

ESP32-D0WDQ6-V3 revision 3.1, flash 16 MiB, identificador 08f9e0d00788.
Tabla de particiones instalada igual al build (3072 bytes comparados).
Respaldo nuevo de tabla/NVS con SHA-256:
`out/board-backups/battery-20261031-final/08f9e0d00788-20261031-194732-critical.bin`.

Carga firmware-only solicitada por el usuario; no se reemplazo LittleFS.
`esptool verify_flash` confirma coincidencia de los 1159776 bytes de firmware
en 0x10000. SHA-256 del binario:
`6c6ad0b229d1fbc54f6b4e0669fbf564d9bac6c6cca25644b23b8b3bdec9ec7f`.
Logs: `out/battery-deploy/flash.log`, `verify-flash.log` y `runtime.log`.

La placa arranca y responde HUB STATUS con manifest=1. El gate posterior no
certifica el deploy: heap de arranque 52196 y minimo 44056 bytes, inferiores a
64/48 KiB. Durante el checkpoint automatico se observa minimo 20068 bytes,
guardado de 6924 ms (settled=1) y loop maximo de 625110 us. Estos limites
permanecen abiertos; una carga verificada no acredita fluidez ni radio aceptada.

ADC con calibracion eFuse disponible. Las lecturas conectada a USB estan entre
4866 y 4906 mV, fuera del rango LiPo 3000..4350 mV; el indicador conserva
desconocido. Maximo ADC observado 7239 us. No se inventa un porcentaje ni se
declara una bateria cargando. El usuario confirma que no hay bateria conectada:
solo alimenta la placa desde el laptop por USB. El estado desconocido es el
resultado esperado de esta prueba; medir una bateria real queda pendiente.

LittleFS informa 11853824/12451840 bytes usados (598016 libres). La reserva de
instalacion es 10% y por ello la transferencia del piloto debe rechazarse por
espacio. La descarga al PC sigue disponible. No se borro contenido para evitar
ese rechazo ni se ejecuto una instalacion USB durante esta comprobacion.

## Acceso

Hub local activo: http://127.0.0.1:8765, servidor `scripts/hub_server.py`.
Chrome/Edge para Web Serial. Puerto USB liberado tras la captura de 25 s.
La aceptacion visual del icono en la placa queda pendiente del usuario.
