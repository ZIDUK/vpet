# Coleccion, Experiencia Y Reproduccion

Revision: 2026-10-25 (coleccion/aprendizaje); actualizacion Preferences
2026-10-31 ([SPEC-LIFE-PREF-001](superpowers/specs/2026-10-31-visible-personality.md)).
Firmware de coleccion cargado y arranque verificado; LIFE-PREF implementado
en codigo local sin flash atribuido a esa revision. Ver
[diseno aprobado](superpowers/specs/2026-10-25-collection-learning-breeding-design.md)
y [plan y evidencia](superpowers/plans/2026-10-25-collection-learning-breeding.md).
Ver [registro de carga y limites](superpowers/plans/2026-10-25-collection-board-delivery.md).

## Revision De Ficha Y Huevos 2026-10-28

En la ficha de un individuo, NEXT recorre ACTIVE/SELECT, BREED, PREFERENCES y
BACK en ese orden. La pantalla de lista y el detalle presentan el sexo de un
huevo como `?`; el perfil persistido conserva M/F para no cambiar el formato
NVS. El sexo se asigna a la identidad al crear el huevo y se revela al eclosionar.
No forma parte de los cuatro bytes de ADN estadistico ni se hereda; el ADN
actual codifica seis stats y dos rasgos. Una futura herencia de sexo requiere
un contrato genetico versionado, no reutilizar estos nibbles.

Preferences muestra el resumen portable `summarize_preference` por dominio
(entrenamiento/combate/exploracion, contexto 0): etiqueta de accion si
`learned`, `---` si `undetermined`, `N/D`/`N/A` si `unavailable`. No usa el
selector AUTO ni el sesgo heredado sin observaciones. Consultar preferencias
no guarda ni modifica la mascota. Tras un commit durable de la accion
preferida puede haber una reaccion transitoria <=1500 ms (no persistida).

Los huevos ocupan una de cuatro plazas igual que los adultos. Aun no existe
liberar/eliminar huevo: no seleccionar ni confirmar una accion de borrado que
la interfaz no ofrezca. La incorporacion de huevos recibidos y un selector de
inventario de huevos son trabajo futuro; el flujo actual crea un fundador local
o un huevo al cruzar.

En la captura del usuario hay tres plazas ocupadas (Firemon M activo, Flamemon
F y un huevo) y una libre. Por capacidad se puede crear un huevo de cruce, pero
el cruce solo es elegible cuando ambos adultos de la misma linea cumplen salud
>=80, saciedad >=60, energia >=70, animo >=60, estan despiertos, sanos y sin
pausa/actividad incompatible ni cooldown. No modificar stats del dispositivo
para forzar la prueba. La elegibilidad actual depende de sus valores vivos.

## Revision De Interfaz 2026-10-26

El usuario confirma que la placa aun muestra "Migrar"; no se interpreta como
aceptacion de la conservacion de progreso ni como autorizacion para migrarlo.
La nueva bienvenida dice "Activar coleccion" y muestra la mascota actual;
mantiene la confirmacion explicita y las mismas reglas de inventario/reserva.
Cuatro plazas visibles, ficha sin ID hexadecimal y seleccion de padres en
dos pasos. Navegar, ver ambos padres y cancelar no generan descendencia.

La vista C++ se separa en `CollectionView.cpp`; `CollectionPanel.cpp` conserva
el controlador y las transacciones. Se reutilizan clips Training de 68px y el
retrato instalado de huevo, sin ampliar LittleFS ni reservar otro framebuffer.
Los candidatos se comprueban al seleccionar, no en cada dibujo. No se cambian
ADN, edades, costes ni requisitos de reproduccion.

Preferencias en placa usa la politica activa residente y el umbral learned
(2 acciones × 3 obs × margen ≥5). Reserva: no disponible, sin atribuir datos
de otro individuo. El simulador consulta politicas en memoria. Guion: plazas
-> ficha -> primer padre -> pareja -> confirmar cruce; el huevo mostrado no
predice sexo, aspecto ni ADN del hijo.
La carga visual se autoriza expresamente tras la galeria; comprobar el estado
real de carga y aceptacion en [estado del proyecto](project-status.md).

## Coleccion E Inventario

- Cuatro plazas totales: un huevo ocupa la misma plaza que un adulto.
- Un individuo activo; los otros quedan congelados, sin crianza, EV, viajes
  ni descanso acreditados mientras estan inactivos.
- La mochila del individuo activo se convierte en el inventario compartido.
  La reserva antigua se conserva; su inventario no se suma automaticamente.
- Migrar, crear fundador, cambiar y cruzar requieren confirmacion explicita.
  Cancelar o abrir la pantalla no crea huevos ni concede objetos.
- El fundador local tiene identidad y ADN propios fijados al crearlo. No
  reemplaza mascotas al llenarse las plazas ni concede inventario inicial extra.
- Cuatro individuos reutilizan el arte instalado. No significa cuatro paquetes
  graficos ni cuatro lineas instalables; el instalador sigue fuera de alcance.

## Reglas Del Cruce

Dos individuos distintos, M/F, de la misma linea instalada y etapa adulta
(actualmente Firemon, Flamemon o Dragfiremon). Ambos sanos, despiertos,
sin lesion, viaje, pausa ni actividad incompatible. Salud >=80, saciedad >=60,
energia >=70 y animo >=60. El sexo no concede ventajas de combate.

Se rechazan parentescos detectables con padres y abuelos registrados. Esto
no prueba ausencia de parentesco mas remoto o desconocido. Cada padre recibe
24 horas de cooldown de tiempo encendido y no pausado de la coleccion.

La cria recibe nueva identidad, sexo independiente, ambos padres y nuevo ADN.
No hereda EV, victorias, dominio de tecnicas, inventario ni recuerdos completos.
El huevo de cruce necesita 30 minutos activo, encendido y sin pausa. Apagar o
dejarlo inactivo no lo incuba; solo se acredita tiempo confirmado por checkpoints.
Los huevos fundadores conservan la eclosion corta habitual.

## ADN Y Mutaciones

Cuatro bytes contienen ocho genes de cuatro bits, cada uno entre 0 y 15.
Los primeros seis corresponden a HP, MP, ataque, defensa, velocidad y mente.
Los otros dos forman el byte de rasgos ya usado por las reglas existentes.

Cada gen se toma de un padre. La seleccion de origen obliga a que ambos
aporten genes de stats, aunque sus valores puedan ser iguales. Por gen hay
una probabilidad de 1/32 (3,125 %) de intentar cambiarlo en -1 o +1, acotado
a 0..15. En los extremos un intento puede no cambiar el valor. Un huevo puede
tener cero, una o varias mutaciones. No genera colores, sprites, especies,
elementos ni tecnicas nuevos. Los genes cambian potencial, no EV entrenados.

Por ejemplo, un gen de velocidad heredado con valor 10 puede mutar a 11:
la cria cambia su techo genetico de velocidad, pero debe entrenar para
aprovecharlo. Los rasgos aportan predisposiciones iniciales al combate y al
descanso; no fijan para siempre sus habitos ni su humor. Entrenar no reescribe
el ADN. Estos cambios se deciden al crear el huevo de cruce.

Shiny y Evil/Umbrio son propuestas futuras, no variantes implementadas ni
resultados posibles del cruce actual. Requeririan un contrato versionado de
variante y recursos visuales compatibles, sin reinterpretar el ADN guardado.
El enojo temporal no convierte por si solo una mascota en una variante oscura.

El recibo conserva semilla, padres y version de reglas. Reintentar el mismo
comando no vuelve a tirar genes ni crea otro huevo. Nueva identidad no exige
que su ADN sea numericamente distinto del de todos los individuos existentes.

## Aprendizaje Acotado

Politica determinista por individuo, sin TinyML ni servicios externos.
Tres dominios: entrenamiento, combate y exploracion; hasta 32 contextos y
ocho acciones por contexto. Historial circular de 256 eventos y secuencia
estricta: el replay no aprende dos veces. Medias adaptativas enteras y
contadores saturados; la experiencia nueva puede cambiar preferencias antiguas.

Los adaptadores del simulador registran sesiones de atributos completadas,
lecciones de tecnicas, tecnicas ejecutadas en encuentros terminados y viajes
reclamados. Usan contexto 0 por dominio; lecciones de tecnicas usan combate,
contexto 1, separado de los resultados de Arena. Cancelar, abrir vistas o
fallar el guardado no acredita experiencia. No hay premio extra de EV/items.

AUTO puede elegir una tecnica aprendida solo entre acciones legales por
equipo, MP y cooldown; conserva el criterio anterior como desempate. Las
ordenes explicitas mantienen sus reglas anteriores. No gasta items ni inicia
entrenamientos o viajes por su cuenta. Preferencias de entrenamiento/viajes
son observables, no decisiones autonomas ni un nuevo sistema de animo.

La herencia conductual transmite solo sesgos relativos entre -25 y +25.
La cria comienza con medias, contadores, secuencias e historial vacios; no
copia experiencia completa ni estados pasajeros como enojo o cansancio.
El contrato portable existe en Python y C++. ESP32 conecta estos eventos y
AUTO mediante `LearningRuntime`, activo despues de confirmar Coleccion.
Mientras siga en modo NVS legacy no acredita politicas nuevas. El simulador
puede guardarlas en su JSON legacy antes de migrar, sin cambiar ADN.

## Arquitectura Y Persistencia

Composicion, no una subclase distinta por especie:

```text
PetDefinition -> apariencia y resolucion de recursos
Pet/PetState + PetProfile -> cuerpo, identidad y parentesco
LearningState -> experiencia y sesgos propios
Collection -> cuatro individuos + mochila unica + recibos
CollectionRepository -> commit atomico y comprobaciones
SimulatorServices / CollectionPanel -> interfaz y efectos de plataforma
```

Las reglas portables no abren archivos ni dependen de Arduino/TFT/NimBLE.
El simulador conserva generaciones JSON con SHA-256 y lectura estricta,
limite de 64 KiB y control de version/escritor. Un registro corrupto/futuro
bloquea, sin volver silenciosamente a una mochila antigua.
El adaptador desktop usa lock de escritor POSIX no bloqueante durante el
commit completo: dos simuladores no pueden confirmar sobre la misma generacion.
En hosts sin `fcntl` se rechaza el guardado de coleccion, sin escribirla.

ESP32 conserva snapshots de cuerpos y metadatos de coleccion en LittleFS,
con actual/anterior/staging, CRC y limite de 24 KiB por generacion. Los cuerpos
se leen por separado: no hay cuatro estados residentes por las cuatro plazas.
Solo se conserva la politica activa; carga, commit y cruce usan candidatas y
politicas parentales temporales. No confundir el coste residente con ese pico.
NVS legacy y su reserva quedan intactos tras la migracion explicita. Una vez
migrado, los guardados ordinarios van a coleccion y no resucitan stock legacy.
Las politicas ESP32 son blobs inmutables ligados a ID, version, secuencia y
CRC, preparados antes del commit que los referencia. La limpieza conserva
las referencias de ambas generaciones y elimina solo huerfanos propios.
Presupuesto separado de politicas: 128 KiB; bloques maximos de 12 KiB.
Politica activa/candidatas y scratch van al heap, no al stack del loop.
Los picos reales de heap/pila y las latencias quedan pendientes de placa.

No se permite reemplazar todo LittleFS con `make deploy`: borraria individuos
y aprendizaje. `make deploy-firmware` preserva el filesystem y exige assets
instalados compatibles, respaldo y autorizacion. La herramienta aun no ofrece
actualizador de assets que preserve datos ni respaldo/restauracion completo
de coleccion. Ninguna prueba host equivale a tolerancia fisica certificada.

## Guion De Demostracion

### Bloqueos De Activacion

La confirmacion de Coleccion conserva la proteccion de sesion: no se activa
durante sueno, pausa de crianza, exploracion, entrenamiento, batalla, otra
accion pendiente, guardado pendiente o almacenamiento bloqueado. Antes el
firmware EN resumia estos motivos como "Not Available". La revision de
mensajes conserva la restriccion y muestra el motivo ES/EN y una indicacion:
encender luz, reanudar crianza, esperar regreso/final de sesion o revisar
guardado. No despierta, despausa, cancela viajes ni confirma automaticamente.
Si el usuario prefiere mantener el descanso, puede activar al despertar.

Prueba del controlador real: ocho causas, ambos idiomas, limites de pantalla,
sin commits, escrituras NVS ni nuevas identidades al rechazar. Ver estado de
esta revision y su despliegue en `docs/project-status.md`.

### Recorrido

1. Opciones -> Coleccion: explicar cuatro plazas, incluyendo huevos.
2. Activar coleccion con confirmacion; mostrar mochila sin stock adicional.
3. Nuevo huevo -> confirmar: mostrar identidad independiente, no una skin.
4. Activar otra mascota y volver: inventario compartido, progreso individual.
5. Con dos adultos aptos: elegir padres, confirmar cruce y mostrar huevo.
6. Explicar incubacion activa, cooldown y potencial genetico, sin prometer
   nuevas formas visuales por mutacion.
7. En el simulador, entrenar/batallar/explorar y consultar Preferencias;
   distinguirlo de TinyML y de lo efectivamente validado en la placa.

Antes de video comercial faltan aceptacion fisica, reinicios/cortes,
sesion larga con BLE y pruebas de politica en el dispositivo real.
