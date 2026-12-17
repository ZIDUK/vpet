# Home Battery: Verificacion Local Del 2026-10-31

REQ-GAME-HOME-BATTERY-001 / AC-GAME-HOME-BATTERY-001.

El usuario autorizo el icono aprobado en la esquina inferior derecha de Home.
El cambio esta implementado localmente; no hay despliegue ni aceptacion fisica.

## Resultado Del Cambio

- Icono 24x12 en (213,120); tres segmentos y estado desconocido.
- Adaptador ADC original T-Display, calibracion eFuse, promedio, EMA e histeresis.
- Muestreo espaciado sin delays ni escrituras de partida; lectura diagnostica
  `VPET_BATTERY` con duracion maxima de muestra.
- Home real de simulador con cinco estados: `out/home-battery/levels.png`.
- Imagen reproducible: `docs/superpowers/mockups/home-battery-indicator-pixels.png`.

## Comprobaciones Ejecutadas

- `pytest -q tests/test_home_battery.py`: 21 aprobadas en 9.57 s, incluido core,
  adaptador real con HAL simulado y pixeles del renderer C++/Pillow.
- `pio run -d firmware/t-display -e tdisplay`: SUCCESS en 7.218 s. RAM estatica
  56676 bytes; app 1153149 bytes. SHA-256 de firmware.bin:
  `e9a5eca1ab3f462aff18f469977e71e3c6745ca929da027172592ab9e9fddf15`.
- `make spec-check`: trazabilidad valida; 13 specs / 54 requisitos.
- `git diff --check`: sin errores.
- `pytest -q` desde raiz intenta recolectar snapshots historicos de out/ y
  falla con 86 conflictos de importacion. Se repitio limitado a `tests/`.
- `pytest -q tests`: 2253 aprobadas y 16 fallidas en 354.80 s. Fallan pruebas
  de Collection, navegacion, pausa/sueno, coordinador de progreso, aprendizaje,
  practica y dos endpoints Hub. Dos endpoints reportan permisos del entorno.
  No hay fallos en las pruebas especificas de bateria. Estos resultados no
  certifican el resto de cambios del arbol compartido.
- Las dos pruebas de endpoints Hub, repetidas con permiso de servidor local,
  pasan (2 en 1.10 s). Quedan 14 fallos funcionales sin resolver de la suite
  amplia; no se repitio toda la suite ni se afirma que pase globalmente.
- `pio test -d firmware/t-display -e native`: 183 exitos y dos expectativas
  desactualizadas de panel (Evolution=5 frente a PetMenu=11); salida de Unity
  termina con SIGINT. Registro: `out/home-battery/native.log`.
- `make verify-local`: falla en Collection/pausa (146 pasan antes del fallo).
  Reporte: `out/local-verification/20261101T002517Z-9b36fff6/report.json`.
- `make verify-local-full`: falla en la misma asercion de Collection/pausa
  (371 pasan antes del fallo). Reporte:
  `out/local-verification/20261101T002616Z-0c8013cd/report.json`.

## Pendiente En Placa

Confirmar circuito original, calibracion efectiva, voltajes, segmentos con
bateria real, tiempos ADC y aceptacion visual. El indicador representa bandas
aproximadas de voltaje, no porcentaje certificado ni deteccion de carga USB.
