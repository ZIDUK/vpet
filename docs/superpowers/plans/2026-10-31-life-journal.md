# Diario E Insignias Implementation Plan

> **For agentic workers:** Use executing-plans para implementar y verificar cada tarea contra su spec.

**Goal:** Conservar 32 hitos y seis insignias sin conceder premios duplicados.
**Architecture:** Proyeccion portable integrada en la transaccion existente;
ring consultable separado del recibo autoritativo.
**Tech Stack:** Python, C++17, CollectionStore/LittleFS, simulador T-Display.

Spec: [SPEC-LIFE-JOURNAL-001](../specs/2026-10-31-life-journal.md).
Estado: propuesto; skill consultada writing-plans. No ejecucion de feature.

## Global Constraints

Seis hitos, 32 entradas, <=4096 bytes serializados adicionales y <=4096 bytes
de memoria adicional. Sin premios, rachas ni historia retroactiva. No ampliar
el limite de snapshot sin presupuesto y revision.

## Tarea 1: Proyeccion Y Codec

REQ-LIFE-JOURNAL-001 / AC-LIFE-JOURNAL-001;
REQ-LIFE-JOURNAL-003 / AC-LIFE-JOURNAL-003.

- Crear `src/core/life_journal.py`,
  `firmware/t-display/lib/vpet_core/src/vpet/LifeJournal.h`,
  `tests/test_life_journal.py` y `tests/life_journal_trace.cpp`.
- Entradas: LifeEvent confirmado y journal actual. Salida: candidato con cursor,
  ring y bitset; no IO, cambios de inventario ni aprendizaje.

- [ ] Crear `test_confirmed_events_and_unknown_clock`: seis eventos,
  cancelaciones, descanso interrumpido/sin recuperacion y fecha desconocida.
- [ ] Crear `test_ring_eviction_preserves_replay_cursor`: 33 entradas, replay
  expulsado, secuencia agotada y campos invalidos. Implementar codec acotado.
- [ ] Probar `test_codec_budget_and_python_cpp_parity` con IDs maximos y CRC.

## Tarea 2: Atomicidad Con Coleccion

REQ-LIFE-JOURNAL-002 / AC-LIFE-JOURNAL-002; migracion de REQ-LIFE-JOURNAL-003.

- Integrar `src/core/collection.py`, `CollectionStore.h/.cpp` y
  `ProgressEvents.h` dentro de `firmware/t-display/lib/vpet_core/src/vpet/`.
- Crear `tests/test_life_journal_persistence.py`; extender harness de cortes
  existente sin otro escritor. Entrada: candidato de transaccion; salida:
  resultado, evento e insignia en la misma generacion confirmada.

- [ ] Probar `test_each_commit_boundary_is_atomic`: fallo en cada fase de los
  seis eventos, ACK perdido y reintento. No reconstruir eventos desde animacion.
- [ ] Probar `test_migrate_empty_and_keep_rewards_unchanged`: save antiguo,
  cuatro individuos con politicas llenas, stock/EV identicos al flujo previo.
- [ ] Medir serializacion y pico de memoria; si rebasa el presupuesto, revisar
  formato antes de integrar. Preservar generacion anterior para recuperacion.
- [ ] Actualizar selectores del indice y documentar migracion real.

## Tarea 3: Consulta Y Aceptacion

Cubre los tres REQ/AC mediante integracion observable.

- [ ] Integrar consulta de solo lectura en Coleccion; resolver etiquetas ES/EN
  y actor historico sin insertar nombres extensos en el ring.
- [ ] Revisar limites a 240x135, diarios vacios/llenos y cambios de individuo.
- [ ] Ejecutar regresiones de coleccion/exploracion, pruebas nuevas,
  `make spec-check`, `make verify-local` y `make verify-local-full` antes de entrega.
- [ ] Medir latencia de cuidado/checkpoint antes y despues en placa, reinicios y
  cortes con partida de prueba; registrar aceptacion fisica aparte del host.
- [ ] Actualizar product-guide.md, architecture.md y launch-video.md con
  restricciones, evidencia y tomas reales. No etiquetar nuevas insignias como
  disponibles antes de implementar y aceptar.

## Evidencia

Tests nuevos son trabajo previsto. Los tests actuales registrados en el indice
solo protegen invariantes previos. Anexar reporte de ejecucion, version de codec,
presupuesto medido y commit real cuando existan; no promover estados al redactar.
