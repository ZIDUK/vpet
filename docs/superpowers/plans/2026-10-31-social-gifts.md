# Encuentros Y Regalos Implementation Plan

> **For agentic workers:** Use executing-plans para implementar y verificar cada tarea contra su spec.

**Goal:** Recordar encuentros y regalar stock sin duplicaciones por reintento.
**Architecture:** Directorio acotado, sesiones optativas, reserva durable en
inventario compartido y coordinador separado del transporte.
**Tech Stack:** Python/C++17, simulador, Hub; BLE NimBLE tras validar protocolo.

Spec: [SPEC-SOCIAL-GIFTS-001](../specs/2026-10-31-social-gifts.md).
Estado propuesto. Skill consultada: writing-plans. Una placa disponible;
pruebas de dos extremos se hacen inicialmente con instancias aisladas.

## Global Constraints

Ocho contactos, alias <=24 bytes UTF-8, directorio <=2048 bytes. Un regalo
pendiente por dispositivo. Sin WiFi, mensajes libres o consumo de stock reservado.
Regalos requieren contrato de canje; contactos pueden implementarse antes.

## Tarea 1: Encuentro Y Directorio

REQ-SOCIAL-GIFTS-001 / AC-SOCIAL-GIFTS-001;
REQ-SOCIAL-GIFTS-002 / AC-SOCIAL-GIFTS-002.

- Crear `src/core/social.py`, equivalente
  `firmware/t-display/lib/vpet_core/src/vpet/SocialSession.h` y
  `tests/test_social_sessions.py`. Integrar codec de coleccion versionado.
- Entrada: apertura/confirmacion, PeerSummaryV1 validado; salida: sesion y
  candidato de directorio. Apertura sola no guarda ni genera premios.

- [ ] Crear `test_double_consent_version_and_duplicate_alias` y
  `test_eighth_ninth_contact_and_explicit_replacement`.
- [ ] Implementar validacion UTF-8/controles, dedupe por ID y consulta sin IO.
- [ ] Probar `test_close_releases_session_resources` con stubs y timeout de
  sesion acotado elegido en el contrato de transporte; excluir gifts pendientes
  de esa cancelacion automatica.
- [ ] Actualizar indice con selectores reales; verificar codec y presupuesto.

## Tarea 2: Regalo Con Reserva

REQ-SOCIAL-GIFTS-003 / AC-SOCIAL-GIFTS-003;
REQ-SOCIAL-GIFTS-004 / AC-SOCIAL-GIFTS-004.

- Crear `src/core/gift_transfer.py`, equivalente portable
  `firmware/t-display/lib/vpet_core/src/vpet/GiftTransfer.h` y
  `tests/test_gift_transfer.py`. Integrar inventory.py, collection.py y
  CollectionStore; consumir DeliveryReceipt de la spec de canjes.
- Entrada: GiftIntentV1, saldo y coordinador; salida: reserva/recepcion/finalizacion
  durable. Dos stores independientes, nunca un diccionario compartido que oculte fallos.

- [ ] Crear `test_five_plus_one_transfer_two_conserves_stock`,
  `test_reserved_units_cannot_be_spent` y `test_unknown_or_full_item_rejected`.
- [ ] Crear `test_disconnect_at_every_phase_and_lost_ack`,
  `test_cancel_racing_recipient_commit` y `test_restore_requires_reconcile`.
- [ ] Implementar un regalo activo, ACK verificado, reserva ligada al ID y
  recuperacion que consulta autoridad antes de liberar unidades.
- [ ] Medir invariantes de stock para todas las permutaciones de reintento,
  cambio de individuo y reinicio. No depender del historial de contactos para dedupe.

## Tarea 3: Adaptadores Y Aceptacion

Cubre REQ-SOCIAL-GIFTS-001..004 en integracion.

- [ ] Revisar adaptador BLE vigente y contrato de huevos antes de asignar un
  servicio de juego; no declarar implementado por tener codec Python.
- [ ] Registrar version, capacidades, tamano maximo, fragmentacion, timeout y
  autenticacion en connectivity.md; acordar identidad con el coordinador de canjes.
- [ ] Conectar UI del simulador/Hub a los dos repositorios y verificar estados
  ofrecido/pendiente/entregado/rechazado con evidencia visible de stock.
- [ ] Ejecutar nuevas pruebas, regresiones de inventario/coleccion/huevos,
  `make spec-check`, `make verify-local` y `make verify-local-full` para firmware.
- [ ] Con dos placas: ambos roles, corte en cada fase, reconexion, salida de
  sesion y prueba de 30 minutos con memoria/latencia registradas.
- [ ] Actualizar connectivity.md, content-packages.md y guia/video con lo
  probado. Una prueba de coordinador no sustituye la de radio entre boards.

## Evidencia Y Dependencias

Tests de huevos registrados hoy protegen comportamiento previo; no verifican
regalos de items. La politica de recuperacion del servicio es una dependencia
explicita para Tarea 2. La segunda placa es requisito de aceptacion fisica,
no impedimento para avanzar en contratos y simulador. No se cambian reglas
de breeding ni se inventa aceptacion de hardware durante este plan.
