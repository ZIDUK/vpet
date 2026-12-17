# Contenido Y Canjes Implementation Plan

> **For agentic workers:** Use executing-plans para implementar y verificar cada tarea contra su spec.

**Goal:** Instalar contenido recuperable y acreditar cada entrega una sola vez.
**Architecture:** Paquete, derecho y mascota separados; instalador USB con
staging; servicio coordinador para entregas; core portable para validacion.
**Tech Stack:** Hub JS/Python, C++17 ESP32/LittleFS, Web Serial; servicio aun por elegir.

Spec: [SPEC-CONTENT-DELIVERY-001](../specs/2026-10-31-content-delivery.md).
Estado: slice instalador USB scope-approved. Tarea 1 (validacion host) hecha;
Tarea 2 (verbos USB + boton Instalar) implementada localmente. Canje/NFC diferidos.
Skill: writing-plans. Sin claves productivas ni blockchain.

## Global Constraints

Cuatro plazas compartidas por huevos/adultos; stock compartido. Mantener WiFi
apagado. Sin reemplazo completo de LittleFS. Reserva libre minima: mayor de
10% y recuperacion medida. Un recibo externo pendiente por dispositivo.

## Tarea 1: Contrato Y Presupuesto En Host

REQ-CONTENT-DELIVERY-001 / AC-CONTENT-DELIVERY-001;
REQ-CONTENT-DELIVERY-004 / AC-CONTENT-DELIVERY-004.

- Revisar `scripts/hub_creator.py`, `src/core/content.py`,
  `scripts/hub_link.py` y formato generado antes de fijar manifiesto publico.
- Crear `scripts/package_validation.py` y `tests/test_package_validation.py`.
- Salida: esquema versionado, limites numericos, canonicalizacion/firma elegida
  y reporte de bytes requeridos; entrada: archivo de autor y capacidad consultada.

- [ ] Medir dos lineas reales, overhead, staging, snapshots/politicas/journals.
- [x] Publicar validacion de paquete con clave de prueba (HMAC pilot-test-1) en
  `scripts/package_validation.py`; fixtures via tests (ZIP en memoria).
- [x] Crear `test_package_rejections_before_writes` y
  `test_budget_includes_old_version_staging_and_reserve`.
- [x] Piloto de firma/host cerrado para instalador; identidad de dispositivo y
  canje siguen abiertos. Validacion host no escribe USB.

## Tarea 2: Instalador Recuperable

REQ-CONTENT-DELIVERY-002 / AC-CONTENT-DELIVERY-002.

- Crear `firmware/t-display/lib/vpet_core/src/vpet/ContentInstallSession.h`,
  adaptador `firmware/t-display/src/ContentInstallAdapter.cpp`, pruebas
  `tests/test_content_install.py` y harness C++ de IO interrumpido.
- Integrar verbos negociados/versionados desde `scripts/hub_link.py` y
  `web/hub/app.js` solo tras cerrar Tarea 1. STATUS actual conserva su contrato.
- Entrada: manifest validado, bloques con offset/hash y confirmacion; salida:
  recibo durable de activacion o rechazo con version previa utilizable.

- [x] Probar `test_cut_at_every_install_phase` y `test_duplicate_block_and_commit`.
- [x] Implementar staging, verificacion final SHA-256, activacion via
  `/packages/active.json` y abort que limpia `/staging` sin tocar NVS.
- [ ] Validar Home, Training, Arena, Exploracion y Evolucion usando otra definicion
  sin cambios de reglas ni codigo por especie. No prometer otro paquete si no cabe.
- [x] Hub Web Serial: boton Instalar + pilot pack; BACKUP sigue cerrado.
  Activacion fisica en placa pendiente de flash/verificacion visual.

## Tarea 3: Derecho De Canje Y Recibo

REQ-CONTENT-DELIVERY-003 / AC-CONTENT-DELIVERY-003; capacidad de REQ-CONTENT-DELIVERY-004.

- Crear `src/core/delivery_receipt.py`, equivalente portable
  `firmware/t-display/lib/vpet_core/src/vpet/DeliveryReceipt.h` y
  `tests/test_delivery_receipts.py`. Integrar CollectionStore y catalogo de items.
- Primero usar coordinador falso de pruebas con reservas durables; contrato de
  servicio productivo se concreta antes de implementar su adaptador.
- Entrada: envelope autorizado, estado/cursor/stock; salida: candidato atomico
  de recibo+stock o recibo+huevo. El proveedor no impone ADN via assets.

- [ ] Crear `test_duplicate_wrong_recipient_gap_and_lost_ack`,
  `test_full_roster_and_stack_keep_entitlement_pending` y
  `test_restored_backup_requires_reconciliation` con dos repositorios independientes.
- [ ] Implementar una secuencia por dispositivo y reserva que nunca expira
  liberando derechos de resultado incierto. Probar fallo del servicio en cada fase.
- [ ] Sustituir selectores de regresion por pruebas reales de estos AC en el indice.

## Tarea 4: Canales Y Entrega

- [ ] Concretar NFC/app: tarjeta de un uso propuesta, credencial validada en
  coordinador y fallback de canje compatible con la plataforma movil elegida.
  Crear spec de canal antes de su integracion; no asumir hardware NFC en placa.
- [ ] Concretar Polygon en otra spec: contrato, identidad, red, finalidad,
  reintentos y reconciliacion con recibo fisico. No desplegar contrato como parte
  del instalador ni almacenar llaves privadas de emisor en el navegador.
- [ ] Ejecutar `make spec-check`, `make verify-local` y antes de firmware
  `make verify-local-full`; pruebas de cortes y presupuesto en placa por separado.
- [ ] Actualizar content-packages.md, vpet-hub.md, architecture.md,
  product-guide.md y launch-video.md con estados comprobados.

## Evidencia

Cada tarea tiene su propia entrega y puede rechazarse sin habilitar las siguientes.
Tests existentes de Creator/Hub son regresiones; no acreditan instalacion ni canjes.
Registrar esquema final, decisiones pendientes resueltas, mediciones y commits
reales antes de promover esta spec. El Hub permanece consult-only en esta redaccion.
