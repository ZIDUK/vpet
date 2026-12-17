# SPEC-CONTENT-DELIVERY-001: Contenido Instalado Y Canjes Recuperables

## Estado Y Aprobacion

scope-approved, 2026-10-31. Usuario prioriza instalador USB Hub (REQ-001/002 y
presupuesto de REQ-004). Canje/NFC/app/BLE (REQ-003 y canales) quedan fuera de
este slice. Piloto de firma: HMAC de prueba `pilot-test-1` solo en host.
Escrituras USB siguen cerradas hasta completar la Tarea 2 del plan.

## Problema

Creator genera contenido local, pero el jugador aun no puede instalar una
linea y recibir su huevo o acreditar un item externo con recuperacion segura.
Un JSON/ZIP valido no demuestra un premio ni autoriza unidades de inventario.

## Objetivo

Completar en entregas separadas la instalacion de recursos y la recepcion
de derechos de juego, conservando la coleccion ante cortes y reintentos.

## Alcance

Hub/Creator, contrato portable de paquete/recibo, instalador USB y adaptador
de almacenamiento ESP32. Canje mediante servicio coordinador accesible desde
el host; prototipo local primero. Canal NFC de app y Polygon como integraciones
posteriores sobre el mismo contrato de entrega.

## Exclusiones

Sin WiFi en placa, descarga ejecutable, reemplazo completo de LittleFS,
marketplace, pagos, cuentas publicas o cambio de reglas por assets. Esta spec
no convierte el ZIP de autor actual en paquete instalable por extension de nombre.
No implementa app NFC ni contrato Polygon en la primera entrega.

## Requisitos

### REQ-CONTENT-DELIVERY-001

Validar manifiesto versionado, hashes/tamanos, emisor autorizado, roles,
clips/anclajes, perfil 240x135 y compatibilidad de motor antes de activar una
version. Rechazar rutas no canonicas, duplicados, enlaces, datos ejecutables
y expansiones fuera de presupuesto. Instalar no crea individuos ni stock.

### REQ-CONTENT-DELIVERY-002

Instalacion explicita con estados `prepared`, `receiving`, `validated`,
`activated` y `aborted`. Escribir por bloques acotados a staging identificado;
activar solo tras verificacion completa y commit durable de referencias.
Conservar versiones referenciadas por individuos, huevos y generacion anterior.
Reintentar un bloque con el mismo offset/hash no duplica ni corrompe datos.

### REQ-CONTENT-DELIVERY-003

Una entrega autorizada indica ID, emisor, destinatario, secuencia, tipo,
contenido/version y cantidad. Items acreditan stock compartido; premio de
mascota crea un huevo con identidad nueva, fijada una vez en el recibo, ocupando
una de cuatro plazas. Releer la tarjeta o repetir solicitud devuelve la misma
entrega. El UID NFC y un archivo local no son autorizacion de emision.

### REQ-CONTENT-DELIVERY-004

Preflight real antes de cualquier escritura: bytes de contenido expandido,
staging, generacion anterior, datos de cuatro individuos, politicas y journals.
Mantener al menos el mayor de 10% de LittleFS y la reserva de recuperacion
medida. Stock/plazas/espacio insuficientes conservan entrega pendiente sin
perder derecho ni truncar cantidades. Exponer motivo y permitir reintento.

## Criterios De Aceptacion

### AC-CONTENT-DELIVERY-001

Un paquete compatible pasa validacion sin cambiar partida. Firma desconocida,
hash incorrecto, clip obligatorio ausente, firmware incompatible, path traversal,
entrada duplicada o expansion excesiva fallan antes de activacion. Cambiar solo
assets no altera dano, EV, tecnicas o reglas de evolucion del mismo estado.

### AC-CONTENT-DELIVERY-002

Cortar en cada fase y reiniciar conserva la version activa anterior o la nueva
completa, nunca una mezcla. Reenviar bloques/confirmacion produce una sola
activacion. Cancelar elimina solo staging propio no referenciado. Comprobar que
NVS, coleccion y politicas no se borraron y que un rollback sigue resolviendo arte.

### AC-CONTENT-DELIVERY-003

Canjear dos veces una tarjeta de un uso devuelve el mismo delivery_id. Tras
commit en placa con ACK perdido, reintentar no agrega stock ni otro huevo.
Con cuatro plazas no se crea un quinto ni se borra un individuo. Rechazar
destinatario/firma/secuencia incorrectos sin mutacion. Restaurar un respaldo
antiguo bloquea nuevas transferencias externas hasta reconciliar con el servicio;
no se afirma proteccion contra firmware modificado o clones hostiles.

### AC-CONTENT-DELIVERY-004

Fixtures con espacio justo, un byte menos, stack justo y stack excedido dan
resultado determinista. El presupuesto incluye la version antigua y staging,
no solo el ZIP. En placa medir dos lineas completas antes de anunciar soporte
para dos paquetes. Una entrega pendiente sobrevive cierre de Hub/reinicio y
solo se considera aplicada cuando hay recibo durable confirmado.

## Contratos Y Compatibilidad

Reusar `PetDefinition` y el contrato de clips de Creator. Definir en el primer
paso de implementacion el esquema publico exacto con limites de archivos,
frames, dimensiones y bytes, obtenido del formato real y preflight; hasta
entonces el validador bloquea escribir y solo produce informe de compatibilidad.
Un manifiesto firma su contenido canonico y lista hashes; firma valida requiere
ademas clave permitida y capacidades admitidas por el motor.

Envelope logico propuesto, sin fijar aun serializacion criptografica:

```text
DeliveryV1 {
  id, issuer_id, recipient_device_id, sequence,
  kind: item_units | pet_egg,
  definition_id, definition_version, quantity,
  authorization_key_id, authorization_proof
}
```

Para `pet_egg`, quantity=1; genoma no se copia del paquete grafico. La identidad
y semilla del nuevo individuo se fijan en el mismo commit que acredita el recibo.
Un pedido pendiente de mascota aun no es un quinto huevo residente.

Propuesta de coordinacion: un emisor logico, secuencia uint64 por dispositivo,
un recibo externo pendiente a la vez, ultimo recibo aplicado y cursor durable.
Secuencia siguiente se aplica atomicamente; duplicado exacto devuelve resultado;
secuencia antigua no aplica; salto exige reconciliacion; mismo ID con otros
datos se rechaza. El servicio conserva historial autoritativo y no avanza otro
pedido hasta resolver el anterior. El cursor no se elimina al limpiar archivos.

Canje: `available -> reserved_for_device -> applied`. Caida de conexion no
libera automaticamente una reserva que podria estar aplicada. El servicio
reconcilia con la placa original antes de liberar/cancelar. Nunca reasignar una
entrega cuyo resultado siga incierto. Una transaccion en Polygon puede respaldar
el registro de canje; no certifica por si misma stock ni escritura fisica.

NFC identifica/localiza una oferta o aporta una credencial de canje validada por
el servicio. No asumir Web NFC disponible en todos los navegadores ni lector
NFC en T-Display. El Hub consume una entrega autorizada cualquiera sea su canal.

## Errores Y Recuperacion

Sin servicio o autenticacion no se crean canjes nuevos; el juego local continua.
Un emisor/receptor desconocido, codec futuro o journal corrupto bloquea esa
operacion sin restablecer stock. Descarga interrumpida se reanuda o cancela;
registro `applied` no se revierte por desconexion. No reinstalar toda la flash.

## Riesgos

LittleFS puede no admitir otro paquete y staging simultaneos. Un firmware que
permite restaurar estado antiguo no garantiza por si solo ausencia global de
clonacion. Identidad de dispositivo, claves, revocacion y recuperacion del servicio
deben resolverse antes de habilitar canjes de valor. Son limites de este flujo,
no razones para cambiar las reglas del juego local.

## Verificacion

Plan: `../plans/2026-10-31-content-delivery.md`. Regresiones actuales prueban
Creator, Hub consult-only y capacidad de coleccion, no este instalador. Agregar
fixtures firmadas de prueba, fallos por bloque/commit, replay, servicio caido,
restauracion y mediciones de recursos. Browser con puerto simulado precede USB
real. Conservar `HUB STATUS` compatible mientras se versiona el protocolo nuevo.

## Preguntas Pendientes

Cerrar limites publicos del paquete, esquema canonico/firma, provision de claves
e identidad, operacion del coordinador y recuperacion tras restauracion. Elegir
credencial NFC de un uso o tarjeta reutilizable con cupos; piloto propuesto: un
uso. Polygon permanece una opcion seleccionada por el usuario, con contrato/red
y finalidad por especificar en una entrega separada. Ninguna decision abierta
habilita el boton Instalar por defecto.
