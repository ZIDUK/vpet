# SPEC-GAME-PRACTICE-MOOD-001: Practica De Tecnicas Y Animo

## Estado Y Aprobacion

Alcance aprobado por el usuario el 2026-10-31 en el chat: separar entrenamiento
de stats y practica de tecnicas, sesiones de 10 segundos, mastery y mood sin EV,
incluido mastery al maximo. El usuario aprobo despues los valores propuestos:
10 segundos, +10 mood, +5 mastery y coste 4 de energia sin EV.
No implementado ni desplegado como parte de esta especificacion.

## Problema

Los stats completos no deben dejar al jugador sin una actividad para mejorar
el animo. La practica actual aplica sus efectos inmediatamente y no da mood.

## Objetivo

Practicar una tecnica durante 10 segundos y mejorar su dominio y el animo,
sin depender de aumentar stats ni consumir objetos.

## Alcance

Practica manual de tecnicas en firmware T-Display y simulador. Se reutilizan
la seleccion de tecnica y los recursos actuales, sin una nueva actividad Jugar.

## Exclusiones

Entrenamiento automatico, exploracion, combate, nuevas tecnicas, cambios de
evolucion y modificaciones de los requisitos de aprendizaje.

## Requisitos

### REQ-GAME-PRACTICE-MOOD-001

La sesion dura 10000 ms de tiempo activo, sin bloquear botones ni renderizado.
Cancelar antes de completar no concede efectos ni consume energia.

### REQ-GAME-PRACTICE-MOOD-002

Al completar, conservar los efectos actuales de practica: coste de 4 de energia,
contador de practica y vinculo; +5 mastery cuando la tecnica este aprendida,
con tope 100. Propuesta de balance nueva: +10 mood con tope 100. No conceder EV
ni modificar el peso por esta actividad. Aplicar los efectos una sola vez.

### REQ-GAME-PRACTICE-MOOD-003

Stats y mastery al maximo no impiden practicar. Conservar restricciones de
etapa, ausencia por exploracion, salud y energia; impedir inicio durante sueno.
La actividad no desbloquea tecnicas por fuera de las reglas existentes.

### REQ-GAME-PRACTICE-MOOD-004

Persistir mediante el flujo recuperable existente, sin pantalla GUARDANDO ni
guardado sincrono bloqueante. Un error real no debe duplicar recompensas.

## Criterios De Aceptacion

### AC-GAME-PRACTICE-MOOD-001

A los 9999 ms no hay premio. A los 10000 ms se aplica una sola vez, incluso
con ticks adicionales. Cancelar antes deja los valores de practica intactos.

### AC-GAME-PRACTICE-MOOD-002

Con mood 95 y mastery 98 de una tecnica aprendida, completar deja ambos en
100 y consume 4 de energia. EV y peso no cambian por el premio de practica.

### AC-GAME-PRACTICE-MOOD-003

Con stats y mastery completos, mood 40 y energia suficiente se permite
completar y obtener +10 mood. Dormido, ausente o con energia menor a 4 se rechaza
sin efectos. No sustituir reglas de etapa/aprendizaje con el nuevo flujo.

### AC-GAME-PRACTICE-MOOD-004

Simulador y firmware coinciden. Reintento de persistencia no duplica efectos;
botones y animacion siguen atendidos durante la sesion.

## Contratos Y Compatibilidad

Preservar NVS, valores numericos de enums y formato de mastery. El temporizador
es transitorio; reiniciar una sesion incompleta no concede efectos.

## Errores Y Recuperacion

Revalidar elegibilidad al completar. Si dejo de ser elegible, cancelar sin
premio. Reutilizar los avisos recuperables y recibos del sistema de progreso.

## Riesgos

Evitar doble aplicacion por ticks, cambios de pantalla o reintentos. El guardado
actual tiene avisos de memoria y latencia pendientes; esta spec no los certifica.

## Verificacion

Agregar pruebas de limites temporales, cancelacion, topes, rechazo y reintento;
verificar paridad Python/C++, compilacion ESP32 y fluidez fisica por separado.
El plan y registro REQ/AC/DEL se preparan tras revision del texto.

## Preguntas Pendientes

Ninguna respecto al balance: +10 mood aprobado. Coste y mastery conservan
los valores actuales. Implementacion pendiente, separada de optimizar assets.
