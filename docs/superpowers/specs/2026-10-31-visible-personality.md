# SPEC-LIFE-PREF-001: Personalidad Visible Basada En Experiencias

## Estado Y Aprobacion

approved, 2026-10-31. Preparado por Codex; aprobado por el usuario el
2026-10-31 con el diseno de Preferences unificadas (sin UI paralela), resumen
portable y reaccion <=1500 ms. Umbrales 3/2/5 y 1500 ms quedan como piloto
versionado medible.

## Problema

La mascota acumula experiencia, pero el jugador no siempre distingue una
preferencia aprendida de una necesidad temporal o una predisposicion heredada.

## Objetivo

Hacer legibles las preferencias por individuo y expresar satisfaccion ante
una actividad preferida completada, sin exigir cuidados nuevos.

## Alcance

Python/C++ portable, ficha de Coleccion y presentacion de reacciones en
simulador/ESP32. Reutilizar entrenamiento contexto 0, combate contexto 0 y
exploracion contexto 0. Lecciones de tecnicas contexto 1 permanecen separadas.
La pagina Preferences existente muestra este resumen (`learned` /
`undetermined` / `unavailable`); no se anade una segunda ficha de gustos.

## Exclusiones

No agrega TinyML, gustos por alimentos, entornos preferidos, autonomia para
consumir objetos, penalizaciones por aburrimiento, enfermedad, longevidad ni
cambios a felicidad, evolucion, ADN, herencia o seleccion AUTO.

## Requisitos

### REQ-LIFE-PREF-001

Producir un resumen de solo lectura por dominio. Solo declarar una preferencia
aprendida cuando existan al menos dos acciones con tres observaciones cada una
y el mayor `mean + bias` supere al segundo por al menos cinco puntos. Empate,
margen menor o evidencia insuficiente devuelve `undetermined`. El sesgo heredado
sin observaciones nunca se presenta como experiencia adquirida.

### REQ-LIFE-PREF-002

Tras confirmar una actividad de la accion preferida segun el resumen anterior
a esa actividad, permitir una reaccion positiva de hasta 1500 ms. Usar recurso
compatible ya disponible o idle como fallback; no exigir nuevos assets. Lesion,
necesidad vigente, sueno, muerte, pausa, huevo, viaje o animacion de accion la
suprimen. No encolarla hasta mas tarde ni agregar letras/barras a Home.

### REQ-LIFE-PREF-003

Consultar/cambiar de ficha no aprende ni escribe. El resumen pertenece al ID
consultado, nunca al individuo anterior. Datos de politica no residentes se
presentan como no disponibles. Nuevas experiencias pueden cambiar la preferencia;
evolucion conserva identidad, politica y semantica del aprendizaje existentes.

## Criterios De Aceptacion

### AC-LIFE-PREF-001

Dadas dos acciones con count=3 y scores=20/15, aparece la primera; con 20/16,
count=2 en una, cero experiencias o empate, aparece indeterminado. Con bias=25
y count=0 no aparece aprendido. Lecciones del contexto 1 no alteran el resumen
de combate contexto 0. Vectores Python y C++ producen resultados identicos.

### AC-LIFE-PREF-002

Dada una actividad preferida y un commit exitoso, se ofrece una sola reaccion
por su recibo; desaparece a los 1500 ms o antes al entrar en un estado prioritario.
Un commit fallido, replay, accion cancelada o reinicio no inicia la reaccion.
Comparar los estados de stats, stock, evolucion y politica con el flujo actual:
son iguales. En Home no aparecen nuevas leyendas ni se oculta un globo necesario.

### AC-LIFE-PREF-003

Dadas mascotas A y B con politicas diferentes, consultar A, B y A conserva
sus bytes y no aumenta secuencias. B sin politica residente no muestra A.
Una secuencia de resultados contrarios puede cambiar la preferencia segun
`LearningState`; evolucionar/reiniciar no la recalcula con datos de otro individuo.

## Contratos Y Compatibilidad

Contrato implementado `summarize_preference(learning, domain, context)`
(`src/core/preference_summary.py`, `vpet/PreferenceSummary.h`):
salida `{state, action, observations, margin}`; state es `learned`,
`undetermined` o `unavailable`, action es nulo salvo learned. Etiquetas via
`preference_display_label` y catalogo de acciones de Preferences. El modelo no
abre archivos, no dibuja y no modifica `LearningState`.

La reaccion (`src/core/preference_reaction.py`, `vpet/PreferenceReaction.h`,
adaptadores `App` / sim) es `{pet_id, receipt, expires_at}` con tiempo monotono
y comparacion segura ante rollover. No se guarda, no se restaura y no se agrega
a una cola. El resumen no necesita schema nuevo.

## Errores Y Recuperacion

Politica ausente no equivale a preferencia neutral inventada. Politica corrupta
mantiene el error del repositorio; no se reemplaza por datos vacios. Un asset
opcional ausente usa idle. Tras reinicio se consulta la politica confirmada.

## Riesgos

El umbral puede tardar en alcanzarse; mostrar indeterminado sin incentivar
repeticion obligatoria. El pet puede preferir una accion temporalmente ilegal:
el resumen no habilita acciones. La reaccion debe respetar las prioridades de cues.

## Verificacion

Plan: `../plans/2026-10-31-visible-personality.md`. AC automatizados:
`tests/test_preference_summary.py`, `tests/test_preference_reactions.py`
(mas regresiones `test_learning` / `test_mood_cues` / Preferences read-only).
Build `pio run -e tdisplay` OK en la revision de implementacion. Pendiente:
validar legibilidad en 240x135, ES/EN y hardware antes de aceptacion visual.

## Preguntas Pendientes

Confirmar en revision de producto el piloto de 3 observaciones, margen 5 y
1500 ms. La primera implementacion debe conservar esos valores juntos en una
politica versionada y medible; cambios posteriores requieren revision de spec.
