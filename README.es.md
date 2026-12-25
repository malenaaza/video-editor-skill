# Editor de vídeo para creadores: un plugin de Claude Code para vídeos hablando a cámara y para vídeos que no grabas

[English](README.md) · **Español**


https://github.com/user-attachments/assets/aa4c613b-1997-4f54-aed8-40265f171824




<img width="1080" height="960" alt="cover-before-after" src="https://github.com/user-attachments/assets/63d6c838-5fdb-4293-abb4-8a602d206b84" />


Un plugin para [Claude Code](https://claude.com/claude-code) que edita en tu propio ordenador vídeos cortos y de YouTube en los que hablas a cámara, con FFmpeg y Whisper. También hace vídeos que no grabas: Reels a partir de unas pocas fotos tuyas y tu voz.

Instala **dos skills**, y Claude elige la adecuada según lo que pidas:

| Skill | Para | Di algo como |
|---|---|---|
| `video-editor` | Vídeos que grabas | "edita este vídeo para Reels" |
| `photo-reels` | Reels hechos con fotos tuyas y tu voz | "haz un Reel con mis 6 fotos y mi voz", "hazme en muñeca de papel" |

Tú sigues siendo el director: te pregunta antes de decidir cualquier cosa que sea cuestión de criterio.

> Esta página es una traducción al castellano de España de la parte del [README](README.md) que más se lee. La lista completa de archivos está solo en inglés, en [docs/architecture.md](docs/architecture.md). Claude te habla en el idioma en el que le escribas; no hace falta que cambies nada para usar la skill en español.

## Qué hace

Hay un manual de usuario en PDF, en español ([docs/video-editor-manual.es.pdf](docs/video-editor-manual.es.pdf)) y en inglés ([docs/video-editor-manual.pdf](docs/video-editor-manual.pdf)).

### Cortes, ritmo y sonido

- Quita repeticiones de toma, pausas, muletillas ("eh", "mm", tarareos) y tramos de silencio, con transcripción palabra por palabra, una segunda pasada para cazar muletillas y una comprobación del movimiento de la boca
- Acelera un poco la forma de hablar (opcional) manteniendo tu tono
- Exportaciones verticales (Reels, TikTok, Shorts) y horizontales (YouTube), y división de grabaciones largas en varios vídeos
- Eliminación de ruido de fondo y zumbido, mejora y nivelado de la voz, efectos de sonido, emojis animados, títulos y etiquetas de producto (con Remotion) y arreglos para material oscuro
- Efectos de sonido: la skill incluye pop, whoosh, destello, caja registradora y, nuevos, un pop suave, un whoosh suave y un obturador de cámara (hechos con Earshot, gratuito y de código abierto, con créditos), y puede usar Earshot, si lo instalas, para hacer más a partir de unas palabras (una puerta, una moneda, teclear) en tu propio ordenador, gratis para cualquier uso; cada efecto se retrasa para que suene más fuerte justo sobre la palabra
- Elección del motor de transcripción: Whisper, o NVIDIA Parakeet (varias veces más rápido en un ordenador sin tarjeta gráfica), con una herramienta que compara los dos sobre tu propia voz antes de cambiar

### Subtítulos, estilo de marca y publicación

- Subtítulos (normales, o con cada palabra iluminada a medida que la dices), títulos, usuario, tarjeta final y logos con los colores y las fuentes de tu marca, guardados una vez y reutilizados, con un aviso cuando un subtítulo pasa demasiado deprisa para leerlo
- Una lista de correcciones de palabras que se guarda una vez y se aplica a todos los vídeos: los nombres de marcas, productos y palabras extranjeras que un transcriptor siempre escribe mal se corrigen en tus subtítulos (y, con Whisper, se le pasan al transcriptor como pista)
- Letras grandes detrás de ti (el efecto de "texto detrás del sujeto"): una palabra gancho o un título en el fondo, con tu figura delante, que aparece cuando lo dices
- Nuevo: cosas que giran a tu alrededor (el efecto órbita): productos, logos, emojis o palabras pasan por delante de tu pecho y luego por detrás de tu cabeza, sin cruzarse con tu cara; en los vídeos con tu recorte, también puedes girar tú alrededor de un globo terráqueo
- Nuevo: pantallas flotantes: tus capturas y vídeos salen volando de tu portátil en las palabras que dices, flotan medio transparentes junto a tu cabeza, cambian de sitio y de tamaño por delante de ti, y vuelven a entrar
- Nuevo: tu look, tu ropa o tu producto cambia con un chasquido de dedos (o al tapar el objetivo): dos tomas unidas en el fotograma exacto, con el fondo alineado y la luz igualada si la cámara se movió un poco
- Nuevo: abre con el resultado y rebobina hasta el principio como una cinta antigua, para que se vea adónde va el vídeo
- Nuevo: congelar y destacar: el vídeo se para en un gesto, la habitación se oscurece y tu figura recortada resalta con tu nombre, o un producto y su precio, como en la presentación de una película
- Nuevo: clones: de dos a cuatro como tú en el mismo plano, hablando entre sí, unidos por una línea que nadie cruza y ajustados para que no se pisen al hablar
- Un paquete listo para publicar para cada vídeo: texto, hashtags y fotograma de portada, o una portada con fotos de tus productos (eliges el fotograma de portada mientras editas; las imágenes de producto ya recortadas se usan tal cual)

### Aspecto, retoque y cámaras

- Suavizado de piel que sigue la cara (cara y cuello, más fuerte en primeros planos), un embellecido ligero opcional (brillo suave, ojeras y blanco de los ojos más luminosos; nunca maquillaje ni cambiar rasgos) y blanqueado de dientes, desenfoque de fondo que mantiene nítidos los productos que sostienes (y que no se añade cuando tu cámara ya desenfocó el fondo), una parte en blanco y negro, un acercamiento lento a tu cara en una frase clave
- Pixela las caras de otras personas que salen en el plano (transeúntes, clientes, niños) y mantiene nítida la tuya: sigue todas las caras, te enseña una hoja para revisarlas, cubre los momentos en que el detector las pierde y comprueba el resultado por si queda alguna cara visible. Las personas pequeñas o lejanas (personal y clientes al fondo de una tienda) necesitan la búsqueda a fondo; solo oculta caras, no voces ni identificadores con nombre
- Una segunda cámara para algunas partes: tu cámara principal graba todo el vídeo y tu iPhone graba algunas partes desde otro ángulo. Si se grabó a la vez, las sincroniza por el sonido y cambia a la imagen del iPhone en esas partes mientras tu voz sigue siendo la de la cámara principal; si se grabaron como tomas separadas, las une. En ambos casos primero hace que los clips del iPhone coincidan (mismos fotogramas por segundo, a ritmo constante, mismo tamaño, HDR convertido en vídeo normal) y marca en la lista de planos qué partes van en cada cámara
- Material en Log (Apple Log, S-Log y otros) convertido con la LUT oficial del fabricante de la cámara
- Revisa cómo se grabó cada vídeo (Blackmagic Camera, la app Cámara del iPhone, móviles Android, Sony, GoPro, DJI) y te dice una vez qué cambiar para mejorar el material: fotogramas por segundo según las luces de tu país, obturador, 4K, sonido Bluetooth, HDR, cámara frontal

### YouTube y Shorts

- Para YouTube: Shorts sacados de tu vídeo horizontal que te siguen como un operador de cámara, ordenados según lo fuerte que sea su arranque y revisados para que no empiecen a mitad de idea ni acaben antes de llegar al punto (en 4:5 o cuadrado cuando un recorte vertical cortaría algo), grabaciones de pantalla con zooms suaves sobre la acción (y una composición con la pantalla encima de ti para Shorts), capítulos para la descripción y miniaturas con tu cara y unas pocas palabras grandes

### Reels con tus fotos (la skill `photo-reels`)

- Un Reel de 20 segundos con seis imágenes tuyas y tu voz: un gancho en letras enormes, un congelado con tu nombre, tú en una avioneta alrededor de un globo que gira, un chat que se escribe y una llamada a la acción, con tus colores y tu fuente
- Tú en muñeca de papel, con tu cara real, grande, sobre un cuerpo pequeño dibujado: entra andando y saluda, conduce entre carteles con tus ideas y frena, se queda encerrada en un ascensor, pisa una alfombra roja, llora hasta flotar, desaparece bajo tus comentarios (o bajo productos de belleza), da su veredicto en un tocador, llena carpetas con lo que nombras, se libra de un montón de archivos «final», salta tus consejos en un videojuego, cambia de ropa girando, se despierta con el despertador, teletrabaja, va a la compra bajo la nieve o se va a dormir: un «arréglate conmigo» de todo el día
- El día a día de la muñeca de papel: canta en la ducha, hace una videollamada con pantalón de pijama, se prueba ropa con nota, llena un carrito mientras sube el total, abre un paquete del que salen productos, enseña un antes y después, se despierta con el café, da consejos en la cinta de correr, cena hasta que llega la cuenta y se queda con el móvil «cinco minutos más» hasta las 2
- La muñeca de papel como editora de vídeo: una línea de tiempo que se acorta al cortar los «eh», una petición a Claude que ordena los clips, la toma 27, una exportación parada en el 99 %, un cierre sin guardar, el antes y después de editar, una pantalla verde (París, la playa, la luna, una ciudad), un vídeo sin cámara, los cambios sin fin de un cliente y un vídeo que se hace viral
- Más escenas de belleza para la muñeca de papel: la mascarilla hasta que suena el timbre, el orden de la rutina, el protector solar como escudo, dos productos en una balanza, el podio de favoritos, una lupa sobre la etiqueta, el cajón de lo caducado, una maleta que no cierra, una ruleta que elige el maquillaje y un directo
- Nochevieja: las doce uvas con las doce campanadas, el cambio de año con brindis y fuegos artificiales, y los propósitos que no van a durar
- Una cabaña en la nieve: la nieve que cae del tejado, la chimenea que calienta la sala, un bloque de hielo que rompe una crema, un muñeco de nieve con labios rojos, un viaje en trineo y una puerta tapada por la nieve
- De compras en la tienda de belleza: «solo voy a mirar», tonos de labial en el brazo, demasiados perfumes, el tique, las bolsas y el último que quedaba
- De la app a la tienda: pedir con el móvil y recogerlo, y probar colores en los labios, los ojos y la piel de la muñeca, preciosos en la app y horribles en el espejo
- Tú en una película de espías: colgada de un helicóptero hasta que se te resbala una mano, bajando entre láseres, cortando el cable a 00:01, quitándote una máscara de goma con otra de tus caras debajo, o una mecha que arde y explota en tu título
- Un retoque suave de tus fotos antes de convertirlas en Reel, muñeca de papel o pegatinas: líneas y piel más suaves, con tus lunares y tus rasgos como son, y maquillaje suave o glamuroso para los conjuntos más elegantes
- Tú como presentadora recortada, tipo pegatina, hecha a partir de fotos, con una pegatina por idea, subtítulos y efectos de sonido suaves (aspecto de álbum de recortes)

### Vídeos sin voz

- Vídeos sin voz, hechos de muchas tomas cortas ("Get Ready With Me"): cada toma se recorta a 3 segundos como máximo, quedándose con el momento de más movimiento, y el vídeo abre con la última toma (el look terminado) como gancho

### Gráficos para explicaciones y vídeos de IA

- Para vídeos educativos: una página web real en una ventana de navegador que se desplaza hasta lo que mencionas y lo resalta, de dos a cuatro cifras que cuentan hacia arriba mientras las dices, y un antes y después con un barrido (un prompt débil y uno bueno), y una lista que marca «tres cosas» una a una mientras las dices (con lo que nombras, o solo 1, 2, 3), una fila de pasos que se iluminan uno a uno para un proceso contado en orden, una barra con nombre y cargo cuando presentas a alguien, una tarjeta de cita que hace aparecer las palabras que lees, una cuenta atrás para «en tres, dos, uno», un anillo que se llena hasta el porcentaje que dices, barras que crecen al comparar cifras, un resaltado tipo rotulador para la frase que recalcas, un botón de suscribirse que se pulsa, títulos de sección en pantalla, notificaciones de mensajes que se apilan mientras las enumeras, y una imagen o un vídeo corto en una ventana en la esquina mientras hablas
- Tarjetas de herramienta para vídeos sobre IA: cuando nombras una herramienta, entran su logo y su nombre; las herramientas nombradas seguidas se apilan, y una herramienta no se vuelve a mostrar durante un rato
- Una ventana de chat de IA para vídeos sobre IA: tu prompt se escribe con clics de teclas, se envía, el asistente piensa y responde palabra a palabra, con los colores de tu marca, horizontal o vertical
- Explicaciones animadas para vídeos educativos: cajas, flechas y un punto que se mueve que muestran cómo funciona algo (cómo un MCP conecta Claude con tu Gmail, cómo viaja una petición), cada una apareciendo al nombrarla, con los colores de tu marca, horizontal o vertical, con pops y whooshes cronometrados con la imagen
- Los gráficos, emojis, etiquetas de producto, zooms y efectos de sonido se colocan sobre la palabra a la que pertenecen, no a ojo: una lista de momentos se empareja con las palabras del corte final (sin distinguir acentos ni mayúsculas), cada uno cae en un fotograma exacto, y avisa cuando una frase no se dice, dos cosas quedan demasiado juntas o hay demasiado cargado

### Planificar, aprobar y reutilizar

- Guion primero: pídele un guion y escribe uno (si aún no tienes tema, te sugiere cinco ideas, cada una con un gancho, y escribe la que elijas) con capítulos, grabaciones de pantalla y Shorts marcados, y de uno a tres clips de IA para ambientar (una metáfora visual, una escena de intro) con prompts listos para pegar en Google Flow u otro generador (o, si decides configurarlo, hechos por ti en tu propio ordenador con ComfyUI: opcional, y solo se ofrece cuando tu tarjeta gráfica puede con ello), todos con el mismo aspecto y nunca para texto, diagramas ni personas reales; después de grabar, hace coincidir cada clip con tu cámara y lo coloca bajo tu voz, y además prepara un texto limpio para tu teleprompter si usas uno (lo pregunta una vez); cuando lo grabas, se queda con la última toma buena de cada frase, te dice lo que te faltó y saca de ahí los capítulos y los Shorts
- Un storyboard que apruebas escena por escena, ofrecido en cada vídeo nuevo: una página en el navegador con un botón Enviar a Claude (no sale de tu ordenador; también puedes abrir el archivo y copiar tu respuesta), con tu borrador reproduciéndose en un marco de móvil, una imagen por escena, una zona segura de las apps opcional y 👍 o ✎ Cambiar en cada escena, o una tabla en el chat, con lo que se dice, lo que se ve en pantalla y para qué sirve cada escena, para que puedas responder "OK 1, 2, 4; cambia la 3: más corta". Una aprobación solo vale para la escena tal como la viste: si la cambias después, vuelve a preguntar, y la exportación final se detiene hasta que todas las escenas estén aprobadas (o digas que exporte igualmente). Las vistas previas y los renders de prueba nunca se retrasan.
- Notas sobre un tramo: después de un borrador marcas un rango ("0:12 a 0:18 cambia: subtítulo más pequeño", "0:30 a 0:36 deja", "0:41 pregunta: ¿por qué el whoosh?") y solo se cambia eso. Las marcas de mantener son promesas, las preguntas reciben una respuesta y ninguna edición, un cambio que se solapa con un tramo a mantener se marca para que decidas tú, y tras editar se comprueba que no se tocó nada fuera de las marcas
- Editar "como este vídeo": dale un reel o un vídeo de referencia y estudia el aspecto, luego mide el ritmo (cada cuánto cambia la imagen, el tramo más largo sin cambios, palabras por segundo y cuándo llega la primera palabra) y, después de editar, mide el tuyo y te dice dónde se diferencia, para que una edición "como este" no acabe a otra velocidad. Toma prestados solo el formato, la tipografía y el ritmo, nunca las frases ni las imágenes del creador
- Varios vídeos en una petición: respondes a las preguntas una sola vez para todos, cada vídeo tiene su propia carpeta y sigue la edición normal (de dos en dos, para no sobrecargar el ordenador), y ves juntos todos los planes de corte y borradores y apruebas cada uno antes de la exportación final. Un vídeo cada vez funciona exactamente igual que antes
- Se da cuenta de si está trabajando en un ordenador temporal de internet (la nube) y no en el tuyo, y te avisa con palabras sencillas de que no puede ver tus carpetas y de que tienes que descargar tus vídeos
- Crea sus propias carpetas: en la primera configuración te pregunta dónde guardar los archivos de trabajo (sugiere `~/video-work`), comprueba que la carpeta no esté en OneDrive, iCloud, Dropbox ni Google Drive (donde los vídeos grandes se quedan sin tiempo) y la crea junto con una carpeta para cada vídeo. Nunca tienes que crear carpetas a mano

### Comprobaciones de calidad y vistas previas rápidas

- Comprueba cada corte por su sonido antes de renderizar (una palabra recortada por la mitad, un resto de una palabra quitada, un corte que pasa como un destello) y lo arregla, conservando o descartando la palabra entera
- Comprueba la apertura de cada vídeo: un primer fotograma negro, una primera palabra recortada, silencio antes de que hables, un efecto de sonido en tu primera palabra, nada que leer con el sonido apagado, y qué dicen los primeros 3 segundos
- Comprueba cada exportación antes de entregarla: fotogramas negros, un fotograma suelto que dejó un corte, imagen y sonido que terminan separados, sonido que se corta, etiquetas de color que faltan, palabras recortadas en un corte, y subtítulos, títulos o etiquetas tapados por los botones de TikTok, Reels o Shorts
- Ejecuta las comprobaciones de la exportación y del arranque en un solo comando que indica qué arreglar en cada problema, vuelve a comprobar tras cada arreglo y se detiene a preguntarte si el mismo fallo vuelve tres veces
- Los gráficos se comprueban contra la cara: para cada título, etiqueta, emoji o producto que aparece, localiza la cara en varios momentos mientras el gráfico está en pantalla, mide cuánta cubre, y falla a partir del 4 % indicando hacia dónde moverlo
- Cambios más rápidos: recuerda qué pasos lentos del render ya están hechos (el retoque, cada gráfico, las letras detrás de ti), así que cambiar un título no rehace el retoque, las máscaras pueden construirse en varios núcleos a la vez (casi el doble de rápido con 4 núcleos en una prueba), y el retoque mismo va ahora al final, después de que apruebes un borrador sin él, y puede enseñarte un tramo de la edición como una vista previa rápida a mitad de tamaño con los gráficos, los subtítulos y el sonido en su sitio. La exportación final se hace siempre completa y se comprueba

No tienes que acordarte de esta lista: pregunta a la skill "¿qué puedes hacer?" y te enseña un menú, y antes de cada edición te sugiere los extras que encajan con ese vídeo.

## Publicar en Instagram

La skill puede publicar un vídeo terminado en Instagram como Reel, con una Story y con hashtags. El script es `plugins/video-editor/skills/video-editor/scripts/instagram/publish_reel.py` (solo biblioteca estándar).

- **Las cuentas se quedan en tu ordenador.** El token de cada cuenta se guarda en su propia variable de entorno, y la skill nunca lo pide en el chat.
- **Tú apruebas cada publicación.** Primero hace una prueba sin publicar y luego muestra la cuenta, el vídeo, el pie y los hashtags, y espera tu sí.
- **Configuración única por cuenta:** una cuenta profesional de Instagram, añadida como evaluadora de una app de Meta que controlas. Las instrucciones de la skill explican los pasos.

## Se adapta a tu ordenador

En el primer uso ejecuta `scripts/detect_setup.py`, que comprueba tu CPU y tu GPU y **prueba a codificar vídeo con cada codificador por hardware que tenga tu FFmpeg**: NVIDIA (NVENC), Intel (Quick Sync), AMD (AMF) y Apple (VideoToolbox). Recomienda el más rápido que de verdad funciona, comprueba si Whisper puede usar una GPU NVIDIA y lee la memoria de tu GPU para decir si el ordenador podría generar vídeo con IA en local. Después te pregunta lo poco que no puede detectar: tus cámaras, si grabas en Log, tus idiomas, tus marcas y adónde van los vídeos terminados. Todo se guarda en `~/.video-editor/my-setup.md`, así que nunca pregunta dos veces.

Los renders de trabajo usan el codificador por hardware por velocidad. La exportación final usa siempre `libx264` a alta calidad, así que el resultado se ve igual en cualquier ordenador.

## Instalación

La skill es un plugin de Claude Code. En Claude Code, escribe estos dos comandos (o pégalos en una terminal con `claude` delante, sin la barra):

```
/plugin marketplace add malenaaza/video-editor-skill
```

```
/plugin install video-editor@malenaaza
```

Con eso se instalan las dos skills. Reinicia Claude Code y pide una edición ("edita este vídeo para Reels: ..."). La primera vez comprueba tu ordenador y te hace unas pocas preguntas de configuración.

**¿Ya la instalaste de la forma antigua** (una carpeta `video-editor` copiada en `~/.claude/skills/`)? Di "actualiza mi skill de video-editor" (o *update my video-editor skill*). Claude actualiza esa copia y luego te pasa al plugin: instala el plugin, hace una copia de seguridad de la carpeta antigua y la quita, para que Claude no encuentre la skill dos veces. Tus ajustes en `~/.video-editor/` se quedan como están.

Funciona en tu ordenador, así que está pensado para Claude Code (la terminal, las extensiones de IDE o la pestaña Code de la aplicación de escritorio de Claude). En un chat normal de Claude.ai no puede acceder a tus archivos ni a tus herramientas instaladas.

### Actualización

Las actualizaciones del plugin llegan por el sistema de plugins de Claude Code. Escribe `/plugin`, abre **Marketplaces**, elige **malenaaza** y actualiza, o activa **auto-update** ahí una vez para que las versiones nuevas lleguen solas. Después empieza una sesión nueva de Claude Code. Si lo permites (te lo pregunta una vez), Claude también comprueba una vez por semana y te avisa en una línea cuando hay una versión nueva; solo contacta con GitHub y no envía nada sobre ti.

- **Tus ajustes están a salvo.** Viven en `~/.video-editor/my-setup.md`, fuera de la skill, y una actualización nunca los toca. Los ajustes de cada vídeo (`retouch.json`) están en la carpeta de ese vídeo.
- **Por favor, no edites los archivos de la propia skill.** Las preferencias van en tus ajustes, y Claude las guarda ahí cuando le pides un cambio ("menos desenfoque", "pon siempre mi logo aquí").
- **¿Quieres tu propia versión de la skill?** Haz una copia del repositorio en GitHub (un "fork") y añade tu copia como marketplace.
- **Sin el sistema de plugins:** aún puedes copiar las dos carpetas de `plugins/video-editor/skills` en `~/.claude/skills/` y decir "actualiza mi skill de video-editor" para actualizarla. Un clon de desarrollador enlazado ahí se actualiza con `git pull`.

### Qué instala en el primer uso

En el primer uso te guía para instalar lo que falte:

- FFmpeg 7+ y yt-dlp
- Python 3.10–3.12 con `openai-whisper` y `faster-whisper`
- Para el retoque, el desenfoque y la comprobación de la boca: `mediapipe` y `opencv-python`, más los modelos de cara y de manos de MediaPipe de Google
- Opcional: Node 20+ para los gráficos de Remotion, rembg para recortar productos en las portadas, y un modelo RNNoise (o `deep-filter` de DeepFilterNet) para quitar ruido
- Si grabas en Log: la LUT oficial del fabricante de tu cámara, que descargas tú

## Qué está probado

Se desarrolló y usó en Windows 11 con un portátil Intel (gráficos Intel Arc, Quick Sync), con vídeos en español y en inglés. NVIDIA se probó en un ordenador de sobremesa con Windows 11 y una RTX 5060 Ti (16 GB): los ajustes NVENC de los renders intermedios (de 1,8 a 4 veces más rápidos que la CPU, con la misma calidad), Whisper en la GPU (unas 4 veces más rápido, con las mismas palabras) y los clips de ComfyUI. Los ajustes de codificadores AMD y Apple y los comandos de macOS y Linux están incluidos pero todavía no se han probado en hardware real. Cada codificador se prueba antes de usarse, así que nunca se elige un ajuste que no funcione en tu ordenador. Los informes y los arreglos son bienvenidos.

Los umbrales de color de la máscara de piel se ajustaron con pieles de claras a medias. La skill le dice a Claude que compruebe la máscara y los ajuste en el primer retoque de cada persona (mira `skin_cr_min` en `scripts/retouch/settings.py`). Los valores de un vídeo van en un `retouch.json` en la carpeta de ese vídeo, para no editar nunca los propios scripts.

## ¿Has encontrado un error, o tienes una idea?

Díselo a Claude con tus propias palabras: "la piel se ve mal en 3:32", "ojalá pudiera añadir música". Guarda una nota en tu ordenador y se ofrece a enviársela al autor. Si dices que sí, escribe un informe corto (sin nombres, carpetas personales, fotogramas ni vídeos), te lo enseña y te da un enlace que lo abre en GitHub ya rellenado: solo pulsas Enviar (hace falta una cuenta gratuita de GitHub). Si hay una dirección de correo configurada, puedes enviarlo por correo.

Los arreglos y las ideas nuevas te llegan al actualizar: "Actualiza mi skill de video-editor" (o *Update my video-editor skill*).

## Pruebas y cambios

`tests/test_skill.py` ejecuta el plan de cortes, los subtítulos y los archivos de filtros sobre un clip pequeño generado (necesita Python, FFmpeg y numpy; la prueba de la clave de color también necesita OpenCV). GitHub la ejecuta en cada envío. `CHANGELOG.md` enumera lo que trae cada actualización.
