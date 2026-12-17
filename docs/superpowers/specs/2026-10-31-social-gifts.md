# SPEC-SOCIAL-GIFTS-001: Encuentros Y Regalos Entre Jugadores

## Estado Y Aprobacion

draft, 2026-10-31, preparado por Codex. Propuesta documental; no certifica
BLE, regalos, ni instalacion. Validacion inicial con dos simuladores.

## Problema

Descubrir una placa no permite recordar con quien jugaste ni regalar unidades
de inventario. Desconectar a mitad de un regalo puede duplicar o perder objetos
si se confunde confirmacion de pantalla con confirmacion durable.

## Objetivo

Crear encuentros consentidos, un directorio pequeno y regalos de stock real
con estados recuperables y limites de confianza explicitos.

## Alcance

Dominio portable, dos instancias de simulador, futuro adaptador BLE de sesiones,
Hub como coordinador de regalos y stock compartido de la coleccion. Primera
version solo transfiere items consumibles conocidos ya instalados en ambos extremos.

## Exclusiones

Sin combate P2P nuevo, rivales entrenados descargados, mensajes libres, nube
social, recompensas por detectar dispositivos, intercambio de adultos, trueque,
creacion de items ni cambios al protocolo de huevos existente. No promete
regalos de valor offline resistentes a restauracion de respaldos.

## Requisitos

### REQ-SOCIAL-GIFTS-001

Abrir/cerrar encuentros por accion explicita. Validar version/capacidades y
confirmar el interlocutor en ambos extremos antes de intercambiar perfil minimo.
Cierre/timeout cancela lo no confirmado y libera recursos de sesion. La
identidad se basa en ID estable, no en nombre visible ni sufijo BLE.

### REQ-SOCIAL-GIFTS-002

Guardar hasta ocho contactos confirmados con ID, alias acotado, especie/etapa
conocida y ultimo encuentro fiable u orden local. Reencontrar actualiza el mismo
registro. Al llenarse, consultar puede continuar pero guardar otro exige elegir
un contacto a retirar; no borrar uno silenciosamente. No almacenar ADN/stock ajenos.

### REQ-SOCIAL-GIFTS-003

Regalar cantidad positiva de stock transferible, con confirmacion del emisor y
receptor y entrega coordinada segun SPEC-CONTENT-DELIVERY-001. Reservar primero
las unidades en el emisor; no pueden consumirse, regalarse ni recuperarse por
timeout mientras el resultado sea incierto. Destinatario acredita una sola vez.
Emisor finaliza el descuento al confirmar aplicacion durable del receptor.

### REQ-SOCIAL-GIFTS-004

Persistir el estado de un regalo pendiente por dispositivo. Reconexion/reinicio
reanuda el mismo ID, contenido y cantidad. El coordinador es autoritativo para
cancelar o finalizar, y bloquea una segunda transferencia incompatible. Una
simulacion de enlace no se presenta como prueba fisica BLE.

## Criterios De Aceptacion

### AC-SOCIAL-GIFTS-001

Con sesion cerrada, anuncios cercanos no crean contactos. Abrir, conectar y
rechazar deja ambas colecciones intactas. Version incompatible falla antes
de perfil. Dos peers con mismo alias se distinguen por ID y confirmacion.
Tras cerrar no quedan escaneo, callbacks o buffers de la sesion activos.

### AC-SOCIAL-GIFTS-002

Confirmar A dos veces ocupa una plaza. Ocho contactos caben en <=2048 bytes
serializados; noveno requiere reemplazo explicito, cancelar conserva los ocho.
Alias UTF-8 validado de <=24 bytes, sin controles, con ajuste visual ES/EN.
Fecha desconocida no inventa fecha; contenido no instalado usa retrato generico.
Eliminar un contacto no elimina recibos de transferencias ni altera inventario.

### AC-SOCIAL-GIFTS-003

Con emisor=5 y receptor=1, regalar 2 termina en 3 y 3. Mientras estan reservadas,
el emisor solo puede gastar 3. Reintentar la entrega no produce 3 y 5. Cantidad
0/negativa, stock insuficiente, item ilimitado/no transferible, mismo dispositivo,
stack receptor lleno o rechazo conservan el derecho a las unidades originales.
Cancelar solo libera reserva tras confirmar que el receptor no aplico el regalo.

### AC-SOCIAL-GIFTS-004

Inyectar corte antes/despues de reserva, acreditacion y ACK. Recuperar converge
a entrega unica o cancelacion acordada; nunca liberar por ACK perdido. Durante
incertidumbre la UI muestra pendiente y no ofrece nuevo envio de esas unidades.
Stock disponible total mas stock reservado pendiente de acreditar se conserva;
una reserva ya acreditada es retencion, no unidades adicionales. Al restaurar
un respaldo se exige reconciliacion antes de nuevas operaciones externas.

## Contratos Y Compatibilidad

`PeerSummaryV1`: protocol_version, capabilities, peer_id, alias,
definition_id, stage_role. Perfil compartido solo despues de consentimiento.
No publicar serial hardware, ubicacion, fecha de nacimiento humana ni genoma.
El protocolo debe negociar transporte; no reutilizar UUID HID como juego.
Just Works no demuestra identidad de propietario: vincular a identidad del
coordinador para regalos, con prueba de posesion de la sesion en ambos extremos.

`GiftIntentV1`: transfer_id, sender_device_id, recipient_device_id,
item_id/version, quantity, collection_generation. Estados durables:
`offered -> reserved -> recipient_applied -> completed`, o `cancelled`
solo si no hubo acreditacion. El coordinador emite la entrega una vez confirmada
reserva durable; los ACK incluyen ID, receptor y resultado verificados.

La reserva es una retencion sobre stock existente; la mochila muestra cantidad
gastable. Cambiar mascota no libera reserva porque inventario es compartido.
Una futura transferencia BLE offline necesitara su propia spec y limites
anti-clon; el piloto de huevos no se asume suficiente para items de proveedores.
Contactos y recibos usan contenedores separados: borrar amigos no borra dedupe.

## Errores Y Recuperacion

Servicio ausente permite consultar contactos y jugar con stock libre; conserva
reserva. Peer desaparecido no autoriza devolver unidades sin reconciliacion.
Memoria insuficiente rechaza sesion sin reiniciar la mascota. Datos corruptos o
futuros bloquean la operacion, sin restaurar una mochila mas antigua.

## Riesgos

Solo hay una placa para pruebas actuales. BLE, consumo, latencia y reconexion
requieren dos placas reales. Retenciones indefinidas necesitan soporte de
recuperacion del coordinador; no ocultarlas al usuario. No afirmar seguridad
contra firmware modificado sin un modelo adicional de confianza.

## Verificacion

Plan: `../plans/2026-10-31-social-gifts.md`. Regresiones existentes de huevos,
coleccion y consumo son referencia de invariantes, no aceptacion de regalos.
Agregar dos repositorios independientes, coordinador falso, fallos de ACK,
replay, cancelacion concurrente, gasto de reserva y prueba de conservacion.
Hardware: dos placas, ambos roles, radio/reconexion y sesion prolongada.

## Preguntas Pendientes

Confirmar piloto de ocho contactos. Cerrar identidad/autenticacion y operacion
del coordinador junto a la spec de canjes. Conseguir segunda placa para aceptar
BLE. Combates con rivales registrados permanecen en el programa previo de
genetica/encuentros/aprendizaje, sin cambiarlo en esta propuesta.
