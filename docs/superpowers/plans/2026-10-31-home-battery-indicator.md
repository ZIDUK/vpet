# Home Battery Indicator Implementation Plan

Spec: [SPEC-GAME-HOME-BATTERY-001](../specs/2026-10-31-home-battery-indicator.md).
Estado: implementado localmente; icono y esquina inferior derecha autorizados
por el usuario. Vista exacta del renderer:
`docs/superpowers/mockups/home-battery-indicator-pixels.png`.
REQ-GAME-HOME-BATTERY-001 / AC-GAME-HOME-BATTERY-001.

## Tarea 1: Caracterizar La Placa

- [x] Localizar documentacion original LILYGO: GPIO14/GPIO34, divisor 1:2.
- [ ] Confirmar correspondencia electrica de esta placa con el circuito original.
- [ ] Medir limites, referencia, calibracion y comportamiento cargando; si no
  hay una senal fiable, acordar hardware alternativo o dejar el porcentaje
  desconocido.
- [x] Definir bandas 3500/3750/4000 mV, promedio de ocho lecturas a 250 ms,
  filtro EMA 1/4 e histeresis 50 mV; fuera de rango o sin eFuse = desconocido.

## Tarea 2: Indicador Home

- [x] Inyectar `unknown` o nivel validado desde el adaptador de plataforma sin
  introducir dependencias Arduino en el core portable.
- [x] Dibujar icono compacto en (213,120), esquina inferior derecha, sin colisiones con la
  navegacion, llamadas o selectores; mantener simulador coherente.
- [x] No escribir el nivel en NVS y no inferir carga por USB conectado.

## Tarea 3: Verificacion

- [x] Probar bandas llena/media/baja/vacia, lectura invalida, ausencia de calibracion y cambios de
  estado; comprobar monotonicidad, ubicacion y ausencia de mutaciones.
- [x] Revisar render 240x135 y colores del icono C++/Pillow.
- [ ] Medir loop/latencia y aceptar fisicamente despues de medir hardware real.

## Evidencia Local

- 21 pruebas focalizadas aprobadas, incluido adaptador real con ADC/control de
  tiempo simulado para cadencia, calibracion ausente, recuperacion y rollover.
  Firmware ESP32 compila. Vista previa en `out/home-battery/`.
- La suite nativa reporta 183 exitos y dos expectativas antiguas de navegacion
  (esperaban Evolution=5 en lugar de PetMenu=11). No se atribuyen a bateria.
- Suite Python `tests/`: 2253 pasan y 16 fallan en integraciones del arbol
  compartido. verify-local y verify-local-full se detienen en Collection/pausa.
- Build final: RAM estatica 56676 bytes y app 1153149 bytes.
- [Detalle de comprobaciones](../reviews/2026-10-31-home-battery-verification.md).
- Despliegue posterior autorizado y verificado por digest; el gate de heap,
  lectura con bateria real y aceptacion visual siguen pendientes. La captura
  USB mide ~4.9 V y conserva desconocido. La suite completa ya pasa tras
  corregir recorridos de prueba antiguos; ver
  [despliegue](../reviews/2026-10-31-battery-deployment.md).
