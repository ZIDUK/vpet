# Personalidad Visible Implementation Plan

> **For agentic workers:** Use executing-plans para implementar y verificar cada tarea contra su spec.

**Goal:** Mostrar preferencias aprendidas por individuo y una reaccion breve.
**Architecture:** Resumen puro sobre LearningState; adaptadores manejan reaccion
y ficha, sin escribir aprendizaje durante consultas.
**Tech Stack:** Python, C++17 portable, pygame/Pillow, PlatformIO T-Display.

Spec: [SPEC-LIFE-PREF-001](../specs/2026-10-31-visible-personality.md).
Estado: Tareas 1 y 2 implementadas localmente (resumen, reaccion, Preferences).
Aceptacion visual/fisica de la reaccion pendiente. Skill consultada: writing-plans.

## Global Constraints

Tres observaciones por accion, dos acciones elegibles, margen minimo cinco.
Reaccion <=1500 ms. Conservar enums, persistencia, AUTO y prioridad de necesidades.
No agregar textos/barras a Home. Datos no residentes se muestran no disponibles.

## Tarea 1: Resumen Portable

REQ-LIFE-PREF-001 / AC-LIFE-PREF-001.

- Crear `src/core/preference_summary.py` y
  `firmware/t-display/lib/vpet_core/src/vpet/PreferenceSummary.h`.
- Consumir `LearningState.estimate`; producir `summarize_preference` con el
  contrato de la spec y equivalente C++, sin IO ni mutaciones.
- Crear `tests/test_preference_summary.py` y `tests/preference_summary_trace.cpp`.

- [x] Agregar `test_evidence_threshold_and_margin`: counts 2/3, scores 20/15,
  20/16, empate, sesgo sin experiencia, dominios separados y no residente.
- [x] Verificar fallo por ausencia de resumen; implementar seleccion de las
  dos mejores acciones elegibles y clasificacion learned/undetermined.
- [x] Agregar `test_python_cpp_vectors_match` con los mismos vectores y verificar
  igualdad de state, action, observations y margin.
- [x] Registrar ambos selectores reales en requirements.json y conservar las
  regresiones de aprendizaje anteriores como tales.

## Tarea 2: Reaccion Y Consulta

REQ-LIFE-PREF-002 / AC-LIFE-PREF-002; REQ-LIFE-PREF-003 / AC-LIFE-PREF-003.

- Integrar `firmware/t-display/src/LearningRuntime.cpp`, `CollectionView.cpp`
  y adaptadores de simulacion; localizar el punto de commit antes de editar.
- Crear `tests/test_preference_reactions.py`; ampliar pruebas de Coleccion.
- Consumir resumen previo + resultado durable + cues; producir reaccion
  transitoria identificada por pet/recibo y lectura correcta de ficha.

- [x] Probar `test_commit_replay_priority_and_rollover`: commit rechazado,
  duplicado, reinicio, nueva necesidad y limite 1499/1500 ms.
- [x] Implementar estado transitorio unico y fallback idle; no reproducir
  efectos cuando un recibo solo se esta recuperando al arrancar.
- [x] Probar `test_summary_switch_is_read_only`: A/B/A, ausencia residente,
  serializacion antes/despues y evolucion conservando ID/politica.
- [ ] Revisar 240x135 ES/EN con necesidades activas; usuario valida la reaccion.
- [x] Actualizar docs/collection-learning-breeding.md, product-guide.md y
  launch-video.md solo con lo realmente implementado/aceptado.

## Verificacion Y Salida

Ejecutar pruebas nuevas y regresiones de learning/cues, luego `make spec-check`
y `make verify-local`. Antes de firmware ejecutar `make verify-local-full`.
Tarea 1: `tests/test_preference_summary.py` cubre AC-LIFE-PREF-001.
Tarea 2: `tests/test_preference_reactions.py` cubre AC-LIFE-PREF-002/003.
Validacion visual humana de la reaccion en placa/simulador sigue abierta.

Salida local: AC-001/002/003 con selectores ejecutados; docs de arquitectura,
estado, guia, contrato coleccion, launch-video, roadmap y Uni analysis
actualizados a "implementado local / aceptacion visual abierta". Commit y
entrega publicada se registran solo cuando existan. No flashear solo por el plan.
