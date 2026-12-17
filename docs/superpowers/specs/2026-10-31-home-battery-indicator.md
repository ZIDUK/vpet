# SPEC-GAME-HOME-BATTERY-001: Indicador De Bateria En Home

## Estado Y Aprobacion

Estado: scope-approved. El usuario aprobo el icono, preciso la esquina inferior
derecha del Home real y autorizo implementarlo el 2026-10-31. Implementado
localmente; aceptacion visual en placa y caracterizacion fisica pendientes.

## Problema

La pantalla Home no permite saber de forma inmediata cuanta carga queda. El
usuario quiere un indicador pequeno y familiar que se vacie progresivamente.

## Objetivo

Mostrar en Home el nivel de bateria medido por el dispositivo, sin interrumpir
el juego ni mostrar datos inventados.

## Alcance

T-Display 240x135, Home en firmware y simulador, adaptador de lectura y pruebas
de ubicacion/estados. Vista del renderer real:
[home-battery-indicator-pixels.png](../mockups/home-battery-indicator-pixels.png).
La propuesta generada inicial en barra superior queda sustituida por esta vista.

## Exclusiones

No agrega carga USB, ahorro de energia, avisos sonoros, cambios al guardado ni
estimaciones basadas en tiempo de juego. El estado de carga solo se muestra si
la placa puede detectarlo de manera confiable.

## Requisitos

### REQ-GAME-HOME-BATTERY-001

Home muestra un icono compacto de bateria de 24x12 en (213,120), esquina inferior
derecha con margen de 3 px, separado de la navegacion. El nivel visible deriva
de una lectura electrica con calibracion ADC; no se infiere por estar
conectada por USB. El relleno disminuye al bajar la carga. Si la lectura esta
ausente, invalida o no calibrada, se muestra bateria desconocida sin porcentaje
ficticio. El indicador no bloquea entrada, dibujo, animaciones ni persistencia.
El estilo aprobado usa marco azul oscuro, carcasa celeste, cavidad interior
oscura y segmentos verdes de carga, como la referencia del usuario y la maqueta.

## Criterios De Aceptacion

### AC-GAME-HOME-BATTERY-001

Con lecturas simuladas de 100%, 65%, 20% y 0%, el icono conserva el mismo marco
y cambia solo su relleno de manera monotona; 0% nunca parece lleno. En 240x135,
el icono queda dentro de Home, no se superpone a selectores, alertas ni
mascota, y no altera la navegacion. Lectura ausente, fuera de rango o no
calibrada se representa como desconocida. El estado de carga aparece solo en
revisiones que ofrezcan una senal comprobada. Una lectura repetida no causa
parpadeo ni escrituras de guardado; las actualizaciones no bloquean el loop.
Verificar renderizado ES/EN y declarar por separado la aceptacion fisica.

## Contratos Y Compatibilidad

El adaptador sigue el [ejemplo oficial LILYGO T-Display](https://github.com/Xinyuan-LilyGO/TTGO-T-Display/blob/master/TFT_eSPI/examples/FactoryTest/FactoryTest.ino):
GPIO14 habilita deteccion; GPIO34 mide VBAT con divisor 1:2. Arduino
analogReadMilliVolts usa la calibracion eFuse del ADC; sin eFuse se conserva
desconocido. Una muestra cada 250 ms, promedio de ocho muestras cada 2 s, filtro
EMA 1/4 e histeresis de 50 mV. Se rechazan valores fuera de 3000..4350 mV.
Los tres umbrales de voltaje son 3500/3750/4000 mV: representan bandas
aproximadas de carga, sin porcentaje ni precision de un fuel gauge.
No cambia NVS, enums ni partidas. No puede detectar una bateria desconectada
si el circuito alimentado por USB entrega un voltaje plausible. No hay senal
de carga fiable en este adaptador y por tanto no se muestra cargando.
El simulador inyecta niveles -1/0/1/2/3; el simulador interactivo usa desconocido.
Una llamada legacy al renderer sin proveedor conserva su salida previa; main
siempre proporciona el nivel. El recorrido dibujado deja 2 px entre la caja de
la mascota y el indicador sin alterar tiempos de movimiento.

## Errores Y Recuperacion

Lectura invalida o sensor no soportado conserva el estado desconocido y no
impide usar Home. No se reintenta en bucle bloqueante ni se registra un error de
guardado. Si se desconoce la conexion de carga, no se muestra el simbolo de
cargando.

## Riesgos

Las bandas no miden capacidad exacta. Carga conectada, tolerancias del divisor,
curva de descarga y variantes de placa pueden alterar el voltaje observado.
La correspondencia de la placa fisica con el circuito original y los tiempos
de lectura siguen pendientes de medicion; no se certifica exactitud fisica.

## Verificacion

`tests/test_home_battery.py` ejecuta el core portable y el renderer C++ real,
compara colores con Pillow, excluye Status y comprueba caja/estado ES/EN.
`scripts/preview_home_battery.py` produce Home y cinco niveles reproducibles.
La compilacion incluye BatteryMonitor; `VPET_BATTERY` expone calibracion, mV,
bandas y tiempo de lectura por USB. Pendiente medir en placa y aceptar su visual.

## Preguntas Pendientes

- Confirmar la revision de T-Display y su entrada/circuito de medicion de
  bateria antes de elegir calibracion, umbrales y nivel de confianza.
- Validar fisicamente voltaje, latencia y resultado visual en la ubicacion aprobada.
