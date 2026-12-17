# SPEC-LIFE-JOURNAL-001: Diario E Insignias De Vida

## Estado Y Aprobacion

draft, 2026-10-31, preparado por Codex. Solicitud de specs autorizada;
reglas propuestas pendientes de aprobacion. No hay entrega de juego.

## Problema

El progreso de cuidado y las experiencias se pierden visualmente al salir
de cada actividad. Un registro ilimitado tampoco cabe en el dispositivo.

## Objetivo

Recordar hitos confirmados y mostrar seis insignias cosmeticas de coleccion,
con un diario pequeno y sin generar una nueva fuente de objetos o stats.

## Alcance

Proyeccion portable de eventos durables, snapshot versionado, consulta desde
Coleccion en simulador/ESP32. Diario compartido con actor individual visible.

## Exclusiones

Sin rachas diarias, penalizacion por no jugar, premios de stock/EV, ranking,
publicacion social automatica ni reconstruccion de una historia que no se guardo.

## Requisitos

### REQ-LIFE-JOURNAL-001

Consumir unicamente resultados confirmados de eclosion, sesion de atributos,
viaje reclamado, batalla terminada, descanso terminado con energia recuperada
y cruce confirmado. Mostrar actor, tipo y tiempo si el reloj era fiable.
Cancelar, abrir menus y rechazar acciones no crean entradas.

### REQ-LIFE-JOURNAL-002

Desbloquear una vez por coleccion seis insignias, una por la primera ocurrencia
de cada tipo anterior despues de activar la funcion. Desbloqueo y evento se
confirman atomicamente con el resultado original. No heredar ni resetear
insignias al cambiar/evolucionar mascota; no asignarlas retroactivamente.

### REQ-LIFE-JOURNAL-003

Conservar las ultimas 32 entradas en orden confirmado, con presupuesto total
serializado nuevo <=4096 bytes por snapshot y scratch/residencia adicional
<=4096 bytes. Expulsar la mas antigua al llegar a 33 sin perder insignias ni
la proteccion de replay. Migracion antigua empieza con diario vacio.

## Criterios De Aceptacion

### AC-LIFE-JOURNAL-001

Una batalla ganada o perdida terminada genera un evento; huir/cancelar no
desbloquea batalla terminada. Reclamar un viaje dos veces conserva una entrada.
Un descanso interrumpido no desbloquea descanso terminado; uno completado
sin recuperar energia tampoco. Reloj desconocido muestra orden, no fecha inventada.

### AC-LIFE-JOURNAL-002

Al interrumpir antes/durante/despues del commit de cada tipo, recuperar deja
resultado e insignia juntos o ambos ausentes. Repetir el mismo recibo no agrega
entrada ni premio. Completar 100 sesiones conserva una sola insignia de entrenamiento
y los efectos normales de las sesiones, sin EV extra del diario.

### AC-LIFE-JOURNAL-003

Tras 33 eventos quedan exactamente los 32 mas recientes y las seis insignias
ya obtenidas. El replay del primer evento expulsado no vuelve a insertarlo.
Cargar un save anterior no cambia stock/ADN/edad y crea diario vacio; version
futura o CRC invalido bloquean sin sobrescribirlo. Medir limite de bytes con
IDs/nombres maximos y cuatro plazas; almacenar IDs, no nombres arbitrarios.

## Contratos Y Compatibilidad

`LifeEvent` propuesto: version, secuencia uint64 de coleccion, pet_id, tipo,
source_receipt, timestamp opcional con flag de validez. Catalogo fijo de seis
tipos versionados. Nombres se resuelven fuera del registro; actor retirado se
identifica como historico sin reutilizar el ID para otra mascota.

`LifeJournal` contiene ring de 32, bitset de seis insignias y ultimo cursor
aplicado. El coordinador asigna la secuencia al confirmar la transaccion; un
replay no asigna otra. El cursor monotono sobrevive a la expulsion del ring;
agotamiento bloquea eventos nuevos sin envolver a cero. Los IDs del journal
no reemplazan recibos autoritativos de stock, cruce o exploracion.

Coleccion, aprendizaje y journal deben compartir la confirmacion recuperable;
no introducir un escritor paralelo ni una segunda escritura sin transaccion.
Versionar el contenedor y probar migracion; no ampliar a ciegas el limite de
24 KiB existente. Si no cabe, bloquear la entrega y ajustar el formato/alcance.

## Errores Y Recuperacion

Error de escritura conserva la generacion anterior o recupera el mismo commit.
Consulta de diario no guarda. No emitir insignias durante replay antes de
resolver la transaccion. Una fecha atrasada no borra ni reordena eventos.

## Riesgos

El journal de cuidado actual busca baja latencia; agregar historiales puede
reintroducir escrituras lentas. Es obligatorio medir el camino de cuidado y
el checkpoint antes/despues. Un ring no es un registro ilimitado de auditoria.

## Verificacion

Plan: `../plans/2026-10-31-life-journal.md`. Regresiones existentes:
coleccion atomica y reclamacion de exploracion. Crear pruebas de proyeccion,
insignias, eviction, migracion, atomicidad y presupuesto con trazas Python/C++.
Hardware: reinicio, corte, navegacion ES/EN y latencia del guardado.

## Preguntas Pendientes

Revisar nombres/arte original de seis insignias y el piloto de 32 entradas.
Validar el presupuesto real antes de aprobar la extension de persistencia.
