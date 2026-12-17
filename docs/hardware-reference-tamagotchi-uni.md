# Referencia De Hardware: Tamagotchi Uni

Fecha de consulta: 2026-10-31. Fuente principal: teardown fotografico
publicado por tomorrow56 (ThousanDIY), basado en un articulo de Monthly I/O
de septiembre de 2023 y actualizado el 28-02-2024:
[100-Yen Gadget Teardown: Tamagotchi Uni](https://note.com/tomorrow56/n/n5aae0ddffa9b?hl=en).
Este resumen registra lo observado/identificado por el autor; no es un esquema
oficial del Uni ni una inspeccion de una unidad vPet.

## Componentes Observados

| Subsistema | Lo que informa el teardown | Implicacion de diseno |
| --- | --- | --- |
| Placa | PCB FR-4 de doble cara, semiconductores SMD y componentes conectados por cables | Integracion compacta fabricada a medida, distinta de una placa de desarrollo |
| CPU, radio y flash | ESP32-S3-WROOM-1 bajo la pantalla; el articulo indica WiFi 2.4 GHz, BLE, 16 MB SPI flash, doble nucleo LX7 hasta 240 MHz, 512 KB SRAM y 384 KB ROM | La memoria nominal del modulo no equivale a memoria libre para juego o contenido |
| Identificacion del modulo | El texto primero menciona una certificacion ESP32-S1-WROOM-1 y luego identifica como montado el ESP32-S3-WROOM-1 | Hay una discrepancia interna en el articulo; confirmar modelo/certificacion con etiqueta y fuente oficial antes de afirmaciones regulatorias |
| Antena | Visible en el extremo derecho de la placa | Pantalla, bateria y gabinete afectan RF; validar antena con el producto cerrado |
| Pantalla | LCD conectado a la placa por conector de 11 pines; panel pegado a soporte plastico y soporte fijado con tornillos | Pantalla y soporte son un conjunto mecanico; no se detallan aqui el controlador ni la resolucion |
| Botones | Goma conductora que cierra patrones del PCB | Reduce piezas mecanicas; la respuesta depende de membrana, contactos y tolerancias |
| Audio | DAC Everest ES8156 por I2S y amplificador Generalplus GPY0031A1-HS011; usa un canal del DAC | Audio dedicado ocupa energia y componentes; el teardown no mide consumo ni volumen acustico final |
| Movimiento | Giroscopio de modelo desconocido para el autor; menciona Let's Dance como uso | Es un indicio de uso, no identificacion suficiente para elegir un repuesto |
| Bateria | LiPo de una celda, etiqueta 370 mAh, fijada con cinta; cables soldados a la placa | La capacidad nominal no prueba autonomia: importan carga, radio, brillo, audio, firmware y envejecimiento |
| Carga y temperatura | Termistor al lado de la celda, sujeto con cinta Kapton; cargador Torex XC6804A4E14R-G con deteccion termica y corriente CC configurable | Bateria, cargador y sensor forman un subsistema de seguridad; un icono de bateria no lo sustituye |
| Regulacion | LDO Torex XC6210B332MR de 3.3 V para el modulo; el articulo cita maximo de 800 mA | Dimensionar por transitorios y temperatura, no solo por consumo promedio |
| Encendido | Interruptor Torex XC6194B3NNER-G; boton para encender y senal STDN para apagar | Definir encendido, apagado y consumo de reposo como parte del diseno portatil |
| USB-C | El autor describe un conector de seis pines para carga: VBUS, GND y CC; no se enumero como USB al conectarlo a PC | El conector no implica canal de datos; documentar carga y servicio por separado |
| Servicio | Pads de prueba para UART y entrada a Download Boot; reset en la cara posterior | Acceso de fabrica requiere fixture/proceso; pads no constituyen un instalador para usuarios |
| Gabinete | Tapa traslucida, tornillos/cubiertas y correa removible | El servicio mecanico, montaje y RF forman parte del producto, no solo de la PCB |

Los datos de flash/SRAM/ROM y ratings de componentes se transcriben de las
identificaciones/datasheets enlazados por el articulo, no son mediciones de
memoria libre, consumo o autonomia del producto ensamblado. El autor comenta
que su unidad seguia funcionando cinco dias despues de cargarla, pero no indica
perfil de uso, brillo o medicion de corriente. No es una especificacion de
autonomia comparable con vPet.

## Comparacion Con La Board vPet

La board de desarrollo documentada en [hardware.md](hardware.md) es una
LILYGO TTGO T-Display clasica con ESP32-D0WDQ6-V3, ST7789 de 240x135, puente
USB-UART, 16 MB de flash fisica, sin PSRAM y sin bateria/cargador integrados
documentados en el firmware actual. Su particion LittleFS es 12,451,840 bytes.

- Uni y vPet son plataformas ESP32 con radio, pero tienen generaciones,
  modulos, pantallas, formato mecanico y subsistemas de energia diferentes.
- El circuito de carga del Uni no prueba que la T-Display pueda manejar con
  seguridad la misma bateria. Confirmar el esquema de la board concreta antes
  de conectar una LiPo o mostrar estado de carga.
- La T-Display presenta USB por puente UART. El Uni del articulo no enumero
  como dispositivo USB de datos. No asumir el mismo canal de actualizacion.
- Ambos tienen 16 MB de flash fisica segun sus respectivas referencias, pero
  sistema, particiones, firmware, NVS y LittleFS reducen el espacio disponible.
  El numero no establece cuantos paquetes caben.
- DAC, amplificador, altavoz y giroscopio se identifican en el Uni; no estan
  documentados como disponibles en la T-Display vPet. Sound o juegos de
  movimiento necesitan una revision de hardware y pruebas propias.
- La antena dentro del Uni cerrado no valida el alcance de la placa vPet
  desnuda ni el de una futura carcasa.

## Como Informa Las Cuatro Areas Del Proyecto

El teardown orienta decisiones fisicas y de servicio. No explica la
arquitectura, genetica ni seguridad del software del Uni; las reglas de vPet
se definen en sus propias specs.

### Personalidad Visible

La personalidad y sus reacciones se calculan con experiencias por individuo y
se dibujan con pantalla/animaciones existentes. No necesitan giroscopio,
NFC, DAC ni nuevos sensores. El audio seria una opcion futura, despues de
integrar altavoz, amplificador y consumo en una revision de board. El estado
de la preferencia debe seguir almacenado con la identidad de cada mascota.

### Diario E Insignias

El diario requiere recibos durables, no SRAM volatil. Un logro se confirma en
la misma transaccion que la actividad para que un reinicio no lo repita. El
teardown no muestra como Uni persiste o recupera su progreso. En vPet hay que
presupuestar LittleFS/NVS con cuatro individuos, politicas, inventario y
copias recuperables; no se debe tratar la flash nominal como espacio libre.

### Contenido Y Canjes

El articulo distingue el USB-C de carga del servicio de datos. El Hub de vPet
usa USB-UART, aunque hoy solo consulta `HUB STATUS`. Definiciones visuales,
recursos instalados y derecho a recibir un huevo/item son datos distintos.
La futura instalacion necesita staging, comprobacion de espacio y activacion
recuperable. NFC no aparece en el teardown: las tarjetas vPet requeririan app,
lector/coordinador y recibo de canje; leer el UID no concede por si solo un item.

### Encuentros Y Regalos

La radio y antena integradas del Uni muestran que un dispositivo portatil puede
incorporar funciones conectadas, pero el teardown no describe el protocolo ni
prueba identidad, antireplay o doble gasto. vPet anuncia BLE como HID; necesita
un protocolo de juego consentido, identidad/version, recibos durables y
conciliacion de regalos tras desconexion o restauracion. Con una sola board se
puede desarrollar el contrato en simulador; aceptar radio exige dos placas.
El teardown no implica que debamos activar WiFi en la board actual.

## Lecciones Para El Producto Fisico

1. Definir desde el inicio carga, comunicacion, depuracion y recuperacion; el
   aspecto USB-C no confirma transporte de datos.
2. Planear antena, bateria, LCD y botones dentro de un layout mecanico y volver
   a medir radio/autonomia con la carcasa cerrada.
3. Disenar bateria, termistor, cargador, regulador e interruptor como sistema
   certificado, separado del indicador visual de bateria.
4. Hacer que UI y assets funcionen en la T-Display actual. Audio, movimiento y
   minijuegos pasan a ser capacidades opcionales de una variante de hardware.
5. Mantener diagnostico y recuperacion como flujo controlado de fabrica; los
   pads del Uni no autorizan escritura de contenido por USB a usuarios.

## Fuentes Y Limites

- [Teardown Tamagotchi Uni, tomorrow56 / ThousanDIY](https://note.com/tomorrow56/n/n5aae0ddffa9b?hl=en): observaciones e identificaciones de componentes.
- [Datasheet ESP32-S3-WROOM-1 enlazado por el articulo](https://www.espressif.com/sites/default/files/documentation/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf): especificaciones del modulo, no del producto completo.
- [Hardware vPet](hardware.md): placa y particiones registradas en este repositorio.

No se abrio fisicamente una unidad Uni ni se verificaron su esquema oficial,
modelo exacto del giroscopio o todos los componentes pasivos. La discrepancia
de denominacion S1/S3 queda pendiente de comprobar en fuentes regulatorias.
