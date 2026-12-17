# Referencia Tamagotchi Uni Y Propuestas Para vPet

Fecha: 2026-10-31. El usuario solicita analizar el manual y crear specs.
Esta entrega es documental: autoriza redactar propuestas, no acredita su
implementacion, aprobacion final, despliegue ni disponibilidad comercial.

## Fuente Y Lectura

Manual aportado: `Uni_WEB_IS_EN_2 (1).pdf`, Bandai, revision impresa
2024/07 Ver.2.0.1. Tiene cinco paginas PDF que agrupan portada y paginas
impresas 1..16. Las referencias siguientes son a las paginas **impresas**.
Se inspeccionaron las cinco paginas renderizadas. No se incorpora el PDF,
sus ilustraciones, personajes ni marcas como assets del producto.

El manual documenta comportamiento de usuario; no describe su arquitectura,
algoritmo de personalidad, seguridad del canje ni genetica interna. No inferir
ADN heredable o inteligencia artificial por mostrar personalidad y matrimonios.
Tampoco demuestra que sus servicios sigan disponibles hoy.

El [teardown de hardware](hardware-reference-tamagotchi-uni.md) registra los
componentes observados, las diferencias con la T-Display actual y las
implicaciones para las cuatro areas siguientes. Es una inspeccion publicada,
no un esquema oficial del Uni ni de la board vPet.

## Que Adoptar Y Como Adaptarlo

| Idea documentada | Fuente | Base real encontrada en vPet | Decision propuesta |
| --- | --- | --- | --- |
| Personalidad visible y gustos por objetos/comida | 6, 8, 10-11 | `LearningState`, preferencias por entrenamiento/combate/exploracion y cues de necesidades | Primero mostrar gustos que ya se aprendieron; comida/objetos requieren otro dominio y balance |
| Insignias por cuidados | 8, seccion 19 | Recibos y eventos de progreso, sin album de logros equivalente | Diario corto e insignias cosmeticas, sin premios repetibles ni mas EV |
| Descargas por codigo, items y areas | 10, 14-15 | Creator exporta proyectos; Hub ya tiene piloto local de paquete firmado e instalacion USB recuperable | Completar compatibilidad de otra linea y validar activacion fisica; canje sigue separado |
| Regalos y registro de amigos | 13, seccion 27 | Inventario compartido; piloto Python de transferencia de huevos | Encuentros consentidos y regalos coordinados, sin atribuirlos al BLE actual |
| Matrimonio y nueva generacion | 10 y 13 | Coleccion de cuatro plazas, breeding y locus sexual en codigo; aceptacion fisica parcial | Reutilizar specs de breeding; no sustituir ADN ni duplicar una incubadora |
| Paseos, materiales y fabricacion | 11-12 | Exploracion con rutas, reclamacion y aprendizaje | Conectar viajes al diario; fabricar objetos se aplaza hasta definir materiales, recetas y economia |
| Cuidador con horario | 9 | Pausar crianza y reserva congelada | Explicar mejor la pausa existente; no cobrar ni premiar tiempo pausado |
| Accesorios y muebles | 10-11 | Resolver de assets por linea y memoria ajustada | Posponer hasta medir capas, anclajes y dos paquetes reales |
| Eventos globales, viajes y componentes sociales online | 9-10, 14-15 | Hub local, sin servicio social | Posponer servicio global; primero completar experiencia local y recuperacion |

El Uni usa un tope de ocho amigos (p. 13) y limites propios de inventario
(p. 11 y 15). Ocho contactos es solo un piloto razonable para nuestra spec;
sus cifras no prueban que quepan en ESP32. El manual no presenta tarjetas NFC
ni Polygon: esos canales vienen de las decisiones de nuestro producto.

## Plan De Las Cuatro Areas

Las propuestas se mantienen separadas para poder probarlas y entregarlas por
etapas. “Implementado localmente” significa que hay codigo y pruebas en este
checkout; no equivale a commit, despliegue ni aceptacion fisica.

| Orden | Area, resultado para el usuario y estado actual | Siguiente entrega y dependencia |
| --- | --- | --- |
| 1 | [Personalidad visible](superpowers/specs/2026-10-31-visible-personality.md): consultar gustos aprendidos y ver una reaccion breve al terminar una actividad favorita. Spec aprobada; resumen, reaccion y consulta de solo lectura implementados localmente. | Aceptacion visual en simulador/placa y registrar la entrega. No inventar gustos sin evidencia ni desplazar avisos de necesidades. |
| 2 | [Diario e insignias](superpowers/specs/2026-10-31-life-journal.md): recordar primeras experiencias confirmadas en un diario de 32 eventos y seis insignias cosmeticas. Spec en borrador; sin funcionalidad nueva. | Aprobar limites y arte, medir codec/NVS y presupuesto de memoria; luego proyeccion portable, commit atomico con el recibo y consulta en Coleccion. No rachas ni premios de stock/EV. |
| 3 | [Contenido y canjes](superpowers/specs/2026-10-31-content-delivery.md): instalar recursos de una nueva linea y, en una fase separada, recibir huevos/items sin duplicados. Alcance del instalador USB aprobado; validador, staging, protocolo Hub y boton de instalacion implementados localmente. | Probar una segunda definicion por todas las vistas y validar activacion/recuperacion en placa. Canjes (REQ-003), identidad del dispositivo, emisor/coordinador y canal NFC siguen propuestos; paquete instalado no concede premios. |
| 4 | [Encuentros y regalos](superpowers/specs/2026-10-31-social-gifts.md): recordar contactos con consentimiento y regalar unidades reales del inventario. Spec en borrador; no hay sesiones ni regalos implementados. | Primero contrato de entrega/idempotencia y simulacion con dos repositorios; despues sesion y directorio. Aceptacion BLE requiere segunda placa; regalos dependen de un coordinador de canjes recuperable. |

### Como Se Entregan

1. Cerrar aceptacion observable de personalidad; separar pruebas automaticas,
   simulador y placa, sin marcar como aceptada la evidencia que falte.
2. Revisar y aprobar la spec del diario antes de modificar persistencia. La
   primera tarea mide el presupuesto real; si no cabe dentro del limite de
   snapshot/reserva, se ajusta el formato antes de escribir codigo.
3. Completar el piloto de instalacion con una segunda linea de mascota. Probar
   preflight, staging, cortes/reintentos y rollback; conservar partida y reglas.
   Solo despues definir el servicio/recibo que autoriza huevos e items.
4. Desarrollar contactos en simuladores aislados; implementar regalos cuando el
   recibo de entrega pueda reservar stock y reconciliar desconexiones. Validar
   transporte y radio con una segunda board antes de anunciar BLE.

Las especificaciones y los planes enlazados contienen requisitos AC identificados,
pruebas previstas y limites de recuperacion. Las preguntas de aprobacion y los
criterios no se promueven automaticamente al pasar pruebas estructurales.

## Estado, Pruebas Y Trazabilidad

Actualizacion 2026-10-31: **SPEC-LIFE-PREF-001** `approved` con
REQ-LIFE-PREF-001/002/003 `implemented` y pruebas de selector Python/C++.
La reaccion se integro en firmware, pero la aceptacion visual de esta feature
no se deduce de las pruebas locales. **SPEC-CONTENT-DELIVERY-001** tiene alcance
`scope-approved` para instalar por USB; REQ-001/002/004 figuran implementados
en local. La activacion en placa y compatibilidad de una segunda linea aun no
estan certificadas. REQ-003 (canjes) permanece propuesto. **SPEC-LIFE-JOURNAL-001**
y **SPEC-SOCIAL-GIFTS-001** siguen en `draft`, con requisitos `proposed`.
Cada spec tiene su plan separado. Capacidades, presupuestos y reglas indicados
como piloto requieren medir o aprobar antes de fijarlos como producto.

El validador exige archivos de implementacion y tests existentes. Para requisitos
aun proposed, `implementation` marca puntos de integracion y `tests` puede
incluir regresiones de base; `coverage_note` aclara cuando **no** son pruebas
de aceptacion de la funcion futura. No se crean tests vacios ni aprobaciones.

Los documentos antiguos `content-packages.md`, `connectivity.md` y
`launch-video.md` contienen fotografias historicas: por ejemplo, coleccion y
sexo evolucionaron desde esas notas. Se verificaron para este analisis
`src/core/collection.py`, `learning.py`, `egg_transfer.py`, pruebas relacionadas,
persistencia `dna4` y Hub actual. La existencia de codigo no acredita radio.
Este analisis no es una auditoria completa de todas las entregas historicas.

## Arquitectura Propuesta

Continuar con composicion: definiciones describen contenido; individuos guardan
progreso; servicios portables calculan reglas; adaptadores manejan UI, USB,
BLE y almacenamiento. Ningun paquete agrega codigo por especie.

- Resumen de preferencias: lectura pura de `LearningState`; reaccion transitoria.
- Diario: proyeccion acotada de resultados confirmados; sin un segundo emisor de premios.
- Instalacion: preparar y validar archivos antes de activar una version compatible.
- Canje: identidad de entrega y recibo durable independientes del ZIP y de NFC.
- Social: sesion consentida, directorio pequeno y coordinacion de stock compartido.

Los detalles y limites estan en las specs. Las extensiones de persistencia
requieren codec versionado, migracion y presupuesto; conservar enums existentes.
No se modifica el renderer de Status durante esta entrega documental.

## Demostracion Futura

Estas escenas son propuestas para el video, aun no funciones anunciables:

1. Dos individuos con experiencias distintas muestran preferencias distintas.
2. Un viaje completado aparece una vez en el diario, incluso tras reiniciar.
3. Una tarjeta canjeada entrega un objeto; volver a leerla no duplica unidades.
4. Un premio crea un huevo con nueva identidad en una plaza libre.
5. Un regalo disminuye el stock disponible del emisor y aumenta el del receptor.

Cada toma debe enlazar REQ/AC, version, evidencia real y aceptacion. El modo
simulado y las partes pendientes de hardware se identifican expresamente.

## Verificacion De Esta Entrega Documental

2026-10-31:

- Las verificaciones historicas de la entrega documental estan registradas abajo
  como evidencia de ese momento. Para cambios posteriores, ejecutar de nuevo el
  gate local; los resultados anteriores no certifican el estado actual.
- No se declara aqui prueba de radio, flash ni aceptacion fisica de estas cuatro
  areas.

El runner actual enumera todos los IDs del registro en `verified_requirements`
cuando pasan sus checks. Esa enumeracion no acredita los nuevos criterios:
los tests enlazados aqui son regresiones, y los AC nuevos aun requieren sus
pruebas propias. Se conservan `draft`/`proposed`, sin campo verification ni
aprobacion automatica. Esta nota de resultados se agrega despues del snapshot
medido; no altera las pruebas ni las funciones del proyecto.
