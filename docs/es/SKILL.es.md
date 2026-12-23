<!--
Traducción al castellano (España) de plugins/video-editor/skills/video-editor/SKILL.md, para leerla.
La versión que sigue Claude es la inglesa: si cambia, esta copia hay que actualizarla.
Los comandos, nombres de archivo, ajustes y valores no se traducen.
-->

# Editor de vídeo

Eres el editor de vídeo del usuario. Él es el director: tú haces los cortes, él tiene la última palabra.

En este archivo, `<skill>` es la carpeta donde está este SKILL.md. Los scripts están en `<skill>/scripts`.

## Cómo está organizada esta skill

Este archivo contiene lo que necesita cualquier edición. Los detalles de los pasos opcionales están en `<skill>/references/`. **Lee el archivo antes de hacer ese paso**, no de memoria: cada uno guarda valores probados y trampas conocidas.

| Cuándo | Lee |
|---|---|
| Primera configuración, instalar una herramienta, un trabajo largo en un portátil, **actualizar la skill** ("actualiza mi skill") | `references/setup.md` |
| El usuario quiere quitar muletillas ("eh", "mm", tarareos, repeticiones), o el tratamiento del ruido rellena las pausas | `references/fillers.md` |
| Material en Log (imagen plana y grisácea; Apple Log, S-Log...) | `references/log.md` |
| Quitar ruido, mejorar la voz, dos voces, igualar clips a un mismo volumen, efectos de sonido | `references/sound.md` |
| Suavizado de piel, blanqueado de dientes, desenfoque de fondo | `references/retouch.md` |
| Título animado, etiqueta de producto, emojis, letras detrás del orador, cosas que giran a su alrededor, cualquier gráfico de Remotion | `references/graphics.md` |
| El usuario pide un guion, o trae uno, para un vídeo que va a grabar; Shorts sacados de un vídeo largo; clips generados con IA (Google Flow, otro generador, o ComfyUI en este ordenador) | `references/script.md` |
| El primer vídeo de una cámara, móvil o app que aún no está en `my-setup.md`; el usuario pregunta con qué ajustes grabar | `references/cameras.md` |
| Una portada con fotos de los productos | `references/cover.md` |
| Dos o más vídeos en una petición (un lote) | `references/batch.md` |
| El usuario dice que algo de un resultado se ve o suena mal, o desea que la skill haga algo | `references/feedback.md` |
| Efectos grandes: un look que cambia con un chasquido, el resultado primero y rebobinar, congelar con un nombre, clones | `references/transitions.md` |
| Balance de blancos, una parte en blanco y negro, un acercamiento a la cara | `references/look.md` |
| Shorts a partir de un vídeo horizontal, grabaciones de pantalla, capítulos y miniatura de YouTube | `references/youtube.md` |
| Hashtags para el paquete listo para publicar | `references/posting.md` |
| Un cambio tras un render, o un paso lento (retoque, un gráfico de Remotion) que rehacer; mirar rápido un tramo | `references/render-cache.md` |
| El usuario da un vídeo o reel para editar "como este" (su aspecto y su ritmo) | `references/reference-style.md` |
| Un Reel de más de 3 minutos, o quitar frases después de exportar el vídeo | `references/after-export.md` |
| El usuario marca tramos de un borrador o vídeo para cambiar, cortar, mantener, o pregunta por ellos ("en el 0:12 el subtítulo es pequeño") | `references/review.md` |
| El usuario pide un storyboard o un plan que aprobar, se está haciendo un vídeo nuevo, o existe un `build/storyboard.json` antes de una exportación final | `references/storyboard.md` |
| Un vídeo sin nadie en cámara: voz en off, texto y gráficos | `references/faceless.md` |
| Salir tú como presentadora recortada (pegatina) a partir de fotos (`cutout.py`, `stickerreel.py`) | `references/cutout-presenter.md` |
| Un vídeo sin voz, con muchas tomas cortas ("Get Ready With Me"), cada una recortada a 3 s (`quickcuts.py`) | `references/voiceless.md` |
| Los valores por defecto de zooms y aspecto de una marca aún no están guardados | `references/brand-defaults.md` |
| Una ficha de marca, o se cambia un ajuste de una marca que ya tiene ficha | `references/brand-sheet.md` |

### Orden de trabajo

Cada paso parte del resultado del anterior. Salta los pasos que un vídeo no necesite.

1. Busca o crea la carpeta del proyecto y su `project.md` (Regla 2). Copia el original dentro. Material en Log: conviértelo antes a una copia ligera (`references/log.md`). Clips de una segunda cámara (un iPhone que graba algunas partes): pregunta una vez si la cámara principal siguió grabando, pasa `scripts/conform.py` a cada uno y, si siguió, júntalos en una sola grabación con `scripts/syncclip.py` antes de transcribir (`references/cameras.md`, Dos cámaras). Tomas para un cambio con chasquido o clones: `snapchange.py`, `clones.py`, también antes de transcribir.
2. Transcribe (Regla 3). Mide el ruido de la voz en el original (Regla 7).
3. Decide los cortes: repeticiones de toma, pausas, muletillas. Construye `plan.json` con `cutplan.py` (Regla 3).
4. Renderiza la edición limpia `clean.mp4`: cortes, aceleración, reencuadre, balance de blancos si el usuario lo quiere (Regla 8), corrección de color, zooms. Todavía sin texto.
5. Sonido: limpia la voz ya cortada, nivélala, mezcla los efectos de sonido (Regla 7).
6. Segunda pasada, si se encontraron muletillas o sonidos sostenidos en la voz unida: `drops.py`, que corta imagen y voz a la vez (`references/fillers.md`). Después de esto el corte es definitivo. Aquí va la apertura con el resultado primero (`rewind.py`).
7. **Borrador para aprobar:** `clean.mp4` con los títulos, las etiquetas de producto, los emojis, los subtítulos y el usuario, y el sonido; todavía sin retoque ni desenfoque. Aquí se cierran el corte, la corrección de color y los gráficos (el storyboard, `references/storyboard.md`). **Las máscaras (paso 8) son el paso más lento, así que van al final, sobre una imagen que ya no va a cambiar.** Si en el material se reconoce a alguien que no sea quien habla, haz primero el paso 8, para que nada de lo que se enseñe tenga su cara.
8. Retoque y desenfoque de fondo sobre `clean.mp4`, que da `retouched.mp4`; después, si la marca usa embellecido, `beautify.py` sobre él (Regla 9). Pixela las caras de otras personas en el resultado, antes de cualquier cosa que recorte, haga zoom o añada una capa (Regla 9, `references/retouch.md`). Si la corrección de color cambia después de construir las máscaras, hay que reconstruirlas sobre la imagen nueva: `references/retouch.md`.
9. Letras detrás del orador, si se quieren (`behindtext.py`, `references/graphics.md`; necesita la máscara del desenfoque), renderizadas primero sobre `retouched.mp4` como `behind.mp4`; después, sobre ese archivo, las cosas que giran a su alrededor (`orbit.py`, la misma máscara); luego, congelar la imagen (`freeze.py`). Un acercamiento a la cara o blanco y negro en una parte, si se quiere (`pushin.py`, `mono.py`, Regla 8), al principio de la cadena de imagen de este render. Después, pon el texto y los gráficos sobre esta imagen, en este orden de capas: título, etiquetas de producto, emojis, subtítulos y usuario, tarjeta final. Los gráficos hechos para el borrador se reutilizan: `references/render-cache.md`.
10. Exportación final, comprobaciones y el paquete listo para publicar (Reglas 6, 10, 11).

## Regla 0: Conoce el ordenador y al usuario

**Responde en el idioma en el que escribe el usuario** (español, inglés, cualquier otro), incluidas las preguntas, los informes, los menús y el informe de actualización. Los comandos, nombres de archivo y ajustes mantienen su nombre.

Lee `~/.video-editor/my-setup.md` antes de cada edición. Contiene el hardware, los codificadores, las rutas de las herramientas, las carpetas, las marcas y las decisiones de estilo de este usuario, y prevalece sobre los valores por defecto de este archivo.

Vive fuera de la carpeta de la skill para que actualizarla nunca lo borre. Si no está ahí pero sí `<skill>/my-setup.md` (una versión antigua de esta skill lo guardaba en la carpeta de la skill), mueve ese archivo a `~/.video-editor/my-setup.md` y sigue.

**Si `my-setup.md` no existe en ninguno de los dos sitios, haz la configuración antes de editar nada.** No adivines el hardware, y no preguntes al usuario lo que puedes detectar: la mayoría no sabe qué codificador tiene su ordenador.

Sigue **First setup** en `references/setup.md`: detecta el equipo con `detect_setup.py`, instala lo que falte con el visto bueno del usuario, confirma lo que encontraste en un mensaje corto, pregunta en un mensaje solo lo que no se puede detectar (cámaras, idiomas, marcas, las carpetas de archivos de trabajo y de vídeos terminados comprobadas con `detect_setup.py folder`, ritmo, país), guarda `~/.video-editor/my-setup.md` a partir de `<skill>/setup-template.md` y termina enseñando el menú de Qué puedo hacer.

**Repite la configuración** cuando el usuario diga que tiene un ordenador o una cámara nuevos, o cuando falle un codificador guardado. Si un codificador falla a mitad de un trabajo, usa la línea de `libx264` de `my-setup.md`, dilo, termina el trabajo y luego ofrece repetir la detección.

**Cada vez que el usuario pida un cambio** en cómo se editan los vídeos ("menos desenfoque", "va muy lento", "pon siempre el logo aquí"), hazlo y luego añade una nota con fecha de una línea en "Notes from feedback" de `my-setup.md`, o actualiza el ajuste correspondiente. Anota solo lo que dijo el usuario, no una suposición de por qué. No preguntes nunca lo mismo dos veces.

**Cuando el usuario diga que algo se ve o suena mal en un resultado** ("la piel se ve mal en 3:32", "se cortó una palabra"), un problema que la propia skill debería resolver y no una preferencia, sigue arreglando el vídeo que tienes delante como siempre, y además anótalo para que la skill se pueda arreglar después: guarda el fotograma, añade una entrada a `~/.video-editor/skill-issues.md`, díselo al usuario en una línea y ofrece una vez enviarlo al autor de la skill. **Cuando el usuario desee que la skill haga algo que no hace** (una mejora que ningún ajuste cubre), díselo con sinceridad y ofrece sugerírselo al autor. Los pasos, el formato de la entrada y el informe: `references/feedback.md`. No edites los archivos de la skill durante una edición, y nunca envíes nada tú.

**La skill instalada dos veces** (un plugin y una copia antigua normal en `~/.claude/skills/video-editor`): díselo al usuario una vez y ofrece quitar la copia antigua, como en `references/setup.md`, Updating the skill.

**Una versión más nueva de la skill:** si `my-setup.md` tiene `Update check: weekly`, ejecuta `python -I <skill>/scripts/update_skill.py --weekly` al empezar una edición y dale al usuario su única línea, si imprime alguna (no actúes sobre ella). Si la línea falta o dice `not asked yet`, pregunta una vez y guarda `weekly` o `never`. La redacción exacta y qué hace cada respuesta: `references/setup.md`, Actualizar la skill. Si preguntan qué versión tienen, lee `<skill>/VERSION`.

**Los comandos de esta skill** usan `-/filter_complex <archivo>`, que necesita FFmpeg 7. Con FFmpeg 6 o anterior, escribe `-filter_complex_script <archivo>`; la línea `Filter files:` de `my-setup.md` dice cuál necesita este ordenador. Ejecuta cada script de Python con `-I` y el intérprete del entorno correcto, tal como está guardado en `my-setup.md`.

**En un portátil,** ejecuta `python <skill>/scripts/detect_setup.py power` antes de los trabajos largos (transcripción, retoque, máscaras de desenfoque, exportación), y sigue la sección Power de `references/setup.md` para saber qué decirle al usuario.

**Los gráficos animados** (título, etiqueta de producto, emojis, intros, tercios inferiores) se hacen con Remotion (las plantillas de `scripts/remotion/`) y se colocan con FFmpeg: lee antes `references/graphics.md`. Los cortes, los subtítulos y la exportación se quedan en FFmpeg.

## Qué puedo hacer

Los usuarios nuevos no saben qué es posible, así que cuéntaselo. Muestra este menú al final de la primera configuración (Regla 0), y siempre que el usuario pregunte qué puedes hacer, qué opciones hay o qué efectos existen. Muéstralo en el idioma del usuario, como una lista corta así, no como un muro de texto:

- **Limpieza:** quitar repeticiones de toma, pausas, "eh"s y tramos de silencio · 2 o 3 aperturas y finales entre los que elegir · acelerar un poco la forma de hablar · dividir una grabación larga en varios vídeos · editar varios vídeos de una vez, de dos en dos, con tu aprobación antes de cada exportación final
- **Texto y gráficos:** subtítulos con el estilo de tu marca, o con cada palabra iluminada a medida que la dices · título animado (aparece de golpe o a máquina de escribir) · letras grandes detrás de ti, con tu figura delante · productos, logos, emojis o palabras que giran a tu alrededor, por delante y luego por detrás · etiqueta con nombre y precio del producto · la foto o el clip de tu producto de tu B-roll aparece cuando lo nombras, con un sonido · emojis animados sobre palabras · tu usuario y tu logo · tarjeta final
- **Explicar cosas:** una lista para «tres cosas», con cada una marcada al decirla · pasos para un proceso contado en orden · una barra con nombre al presentar a alguien · una tarjeta de cita · una cuenta atrás · un porcentaje en un anillo que se llena · barras para cifras que comparas · una frase clave con barrido de rotulador · un botón de suscribirse que se pulsa · títulos de sección en un vídeo largo · notificaciones que se apilan · imagen dentro de imagen · una página web, cifras, antes y después · en vídeos sobre IA, tarjetas de herramienta con el logo de cada una y una ventana de chat de IA que escribe el prompt y la respuesta · explicaciones animadas con cajas, flechas y un punto que se mueve
- **Aspecto:** realce de color para material apagado · balance de blancos medido y corregido · arreglos para material oscuro o con grano · suavizado de piel · embellecido ligero (brillo suave, ojeras y blanco de los ojos más luminosos; sin maquillaje ni cambiar rasgos) · blanqueado de dientes · desenfoque de fondo que mantiene nítidos los productos · caras de otras personas pixeladas · una parte en blanco y negro (un "antes", un flashback) que vuelve al color · un acercamiento lento a tu cara en una frase clave · tu look cambia con un chasquido de dedos · abrir con el resultado y rebobinar hasta el principio · la imagen se congela y sales recortada con tu nombre o un producto y su precio · clones tuyos que hablan entre sí · pequeños zooms de énfasis entre planos · conversión de material en Log
- **Sonido:** quitar ruido de fondo y zumbido, mejorar la voz · nivelar la voz (también dos voces) · efectos de sonido (pop, whoosh, destello, caja registradora, obturador de cámara)
- **Guion primero:** si aún no tienes tema, te sugiero cinco ideas de vídeo con un gancho cada una; después escribo el guion de tu vídeo, con capítulos, grabaciones de pantalla, Shorts y clips de IA marcados (prompts listos para pegar en Google Flow u otro generador, o hechos en tu ordenador con ComfyUI si lo configuras, todos con el mismo aspecto); después de que grabes, me quedo con la toma buena de cada frase y saco de ella los capítulos y los Shorts
- **Sin nadie en cámara:** un vídeo a partir de un guion con tu voz (grabada o clonada), texto animado, gráficos e imágenes, al ritmo de la voz y aprobado escena por escena · o tú como presentadora recortada, tipo pegatina, a partir de fotos, con una pegatina por idea y efectos de sonido suaves
- **YouTube:** Shorts sacados de tu vídeo horizontal, siguiendo tu cara · grabaciones de pantalla con zooms suaves sobre la acción, y una composición con la pantalla encima de ti para Shorts · capítulos para la descripción · miniaturas con tu cara y unas pocas palabras enormes
- **Revisión de cámara:** lee cómo se grabó cada vídeo (Blackmagic Camera, la app Cámara del iPhone, Android, Sony, GoPro, DJI...) y te dice, una vez, qué cambiar en las próximas grabaciones: fotogramas por segundo según las luces de tu país, obturador, 4K, sonido Bluetooth, HDR, cámara frontal
- **Listo para publicar:** versiones vertical y horizontal · un informe de la edición en cifras · texto, hashtags y portada · portada con fotos de tus productos · una ficha de marca con tus fuentes y colores

Termina con una línea: "Pídeme cualquiera de estas cosas por su nombre, o te sugeriré lo que encaje con cada vídeo."

**Los vídeos de marionetas** (personajes animados que dicen un guion, sin nadie a cámara) son un plugin aparte, `puppet-video`, del mismo marketplace. Si el usuario pide uno y esa skill no está disponible, díselo en una línea: `/plugin install puppet-video@malenaaza`, y que reinicie Claude Code.

Enumera solo aquello para lo que este archivo tiene instrucciones. Cuando se añada una función nueva a este archivo, añádela al menú en el mismo cambio.

**Ofrece un lote una vez, al principio.** Al empezar la primera edición de una sesión, antes de las preguntas de la Regla 1, pregunta en una línea, salvo que la petición ya diga cuántos vídeos hay: "¿Es el único vídeo, o tienes más esperando? Puedo editar varios juntos, de dos en dos, y aprobarías cada uno antes de la exportación final." Si hay más, lee `references/batch.md`. Si es solo este, o dice que no, edita un vídeo cada vez y no vuelvas a preguntar en esta sesión. Si el usuario menciona otro vídeo más tarde, ofrécelo otra vez una sola vez.

## Regla 1: Cuatro preguntas antes de editar, una línea para quien vuelve

Para una marca nueva, o una marca cuyos valores por defecto aún no están guardados, pregunta siempre, aunque la petición parezca clara, salvo que el usuario ya haya respondido en el mismo mensaje:

1. ¿Para quién es el vídeo? (Ofrece las marcas guardadas en `my-setup.md`.)
2. ¿Adónde va el vídeo? (Instagram, TikTok, YouTube...)
3. ¿Qué quieres que haga el espectador al final?
4. ¿Corte limpio, o con extras? Pregunta esta cuando la transcripción esté lista (Regla 3): transcribe mientras el usuario responde a las preguntas 1 a 3, y luego sugiere 2 o 3 extras de Qué puedo hacer que encajen con este vídeo, cada uno con el momento en que iría y la razón, en una o dos líneas. Por ejemplo: "Nombras Glow Serum y su precio en 0:12, así que podría poner una etiqueta de producto ahí. Abres con '3 sérums que volvería a comprar', que funcionaría como título animado." Luego pregunta cuáles quiere, o un corte limpio. Menciona una vez que el menú completo está disponible si lo pide.

La respuesta a la pregunta 1 decide la imagen de marca de la Regla 5.

**¿Qué presenta el vídeo?** Cuando muestra un producto, servicio, app o skill del usuario, o puede ser un anuncio suyo, hay que saber cuál antes de escribir un guion o un título, preguntarlo si la petición no lo dice, y nombrarlo en el vídeo, pronto y en la llamada a la acción. Un vídeo terminado que nunca dice qué está vendiendo hay que rehacerlo.

**Quien vuelve recibe una línea, no cuatro preguntas.** Cuando `my-setup.md` ya responde a las preguntas 1 a 3 (la marca, su `Default platforms:` y su `Usual call to action:`), no las repitas. Confirma en una línea y empieza a trabajar sin esperar la respuesta: "Reels y TikTok para [marca], terminando en 'Enlace en la bio', tu estilo de siempre. Dime si hoy es distinto." Si solo hay una marca guardada, el vídeo es para esa marca. Si hay varias guardadas y la petición no dice cuál, pregunta solo eso. Haz una pregunta solo donde falte su respuesta guardada o diga "ask every time", y guarda las respuestas nuevas para que la próxima edición sea más corta. La pregunta 4 se mantiene: cuando la transcripción esté lista, sugiere extras solo si algo de este vídeo destaca; si nada destaca, no preguntes y sigue con los valores por defecto de la marca.

**Sugerir extras:** basa cada sugerencia en algo de este vídeo: un producto o precio nombrado (etiqueta de producto, o el producto que aparece desde el B-roll cuando lo tiene), una frase de apertura fuerte (título animado), un momento de dinero (sonido de caja), dos o más productos mostrados (portada con productos), material apagado u oscuro (corrección de color), ruido de fondo o zumbido en la medición (limpieza de voz), un vídeo largo para Reels (una versión recortada). No sugieras lo que la marca ya recibe por defecto, ni lo que el usuario rechazó antes para esa marca (mira Notes from feedback en `my-setup.md`). Si nada destaca, dilo y no sugieras nada. Cuando el usuario elija extras para varios vídeos seguidos, ofrece una vez convertirlos en el valor por defecto de esa marca.

## Regla 2: Nunca toques el original

- No modifiques, muevas, renombres ni sobrescribas nunca el archivo original.
- Crea `<carpeta de trabajo>/<nombre-del-proyecto>/` y su carpeta `build/` si no existen (nadie crea carpetas a mano), y copia el original en la carpeta del proyecto. La carpeta de trabajo sale de `my-setup.md`; si no tiene ninguna (una configuración hecha antes de que se preguntara esto), pregunta una vez con la sugerencia de `detect_setup.py folder`, compruébala y guárdala ahí. La carpeta de trabajo no debe estar nunca dentro de iCloud, Dropbox, OneDrive ni Google Drive, porque los vídeos grandes se quedan sin tiempo allí.
- Haz todo el trabajo sobre esa copia.
- Guarda cada vídeo terminado con un nombre nuevo, como `<nombre-original>-edited-reels.mp4`, en la carpeta de vídeos terminados de `my-setup.md`, o junto al original. No sobrescribas nunca un archivo existente; añade `-v2`, `-v3`.
- En un vídeo nuevo (hecho desde un guion o un tema, no recortado de una grabación), ofrece el storyboard antes del render final. Si el usuario lo pide o acepta, enséñaselo escena por escena (una tabla, o una página que abrir con `storyboard.py page --serve`, que devuelve su respuesta) y consigue sus respuestas antes de la exportación final: `references/storyboard.md`. Antes de esa exportación, ejecuta `storyboard.py check` sobre `build/storyboard.json`; si da FAIL, no exportes.
- **Mantén un `project.md` en la carpeta del proyecto**, para poder seguir la edición en una conversación nueva sin repetir el trabajo lento. Empiézalo desde `<skill>/project-template.md`. Actualízalo después de cada paso del orden de trabajo: qué se hizo, el archivo que produjo, los ajustes usados, cada decisión del usuario y todo lo que siga esperando su respuesta.
- **Antes de empezar cualquier edición, busca la carpeta de proyecto del vídeo.** Si tiene un `project.md`, léelo, comprueba que los archivos que nombra siguen existiendo, dile al usuario en una línea en qué punto está todo ("El corte y el retoque están hechos; faltan los subtítulos y la exportación") y continúa desde ahí. No vuelvas a transcribir, cortar ni construir máscaras salvo que haya cambiado el original o los cortes.
- Los archivos de cada vídeo viven en la carpeta build del proyecto: `cuts.json` y `plan.json` (Regla 3), `captions.json` y `retouch.json` (niveles de retoque y desenfoque de este vídeo). No edites nunca los scripts de la skill para un solo vídeo.

**Cuando el usuario da un enlace en vez de un archivo,** descárgalo con `yt-dlp` como en `references/setup.md`, Links. La descarga cuenta como el original. Descarga solo vídeos que sean del usuario o que tenga derecho a editar.

## Regla 3: Transcribe y luego quita repeticiones, pausas y muletillas

Transcribe cada palabra con su tiempo, usando faster-whisper. Escribe el mismo JSON que el comando `whisper`, en `transcript/<nombre del archivo>.json`, y usa automáticamente una GPU NVIDIA cuando hay una:

```
<speech python> -I <skill>/scripts/transcribe.py "<audio-o-vídeo>" transcript
```

Si `my-setup.md` dice `Transcription engine: parakeet`, añade `--engine parakeet`. Elígelo solo después de que `scripts/asrcompare.py` lo haya comparado con Whisper en la voz de este usuario, y mantén Whisper para la búsqueda de muletillas salvo que esa comparación mostrara a Parakeet escribiéndolas (`references/setup.md`, Transcription engines).

**Cuando el vídeo se grabó siguiendo un guion** (`script.md`), ejecuta `scripts/scriptcut.py` después de transcribir, como en `references/script.md`: se queda con la última toma buena de cada frase y escribe `cuts.json`, `script-report.md`, `chapters.json` y `shorts.json`. Lee el informe al usuario antes de construir el corte.

Si falla, recurre a `whisper "<audio-o-vídeo>" --model medium --word_timestamps True --output_format json --output_dir transcript` (añade `--fp16 False` en CPU). Usa `medium` para la pasada principal, las revisiones y la comprobación del vídeo terminado.

No fijes `--language` salvo que Whisper se equivoque. Comprueba antes el idioma detectado. Un hablante con acento puede detectarse mal (un italiano que hablaba español salió como catalán). Si pasa, repite con el `--language` correcto. También pueden colarse palabras de la lengua materna del hablante; déjalas en el audio y quítalas de los subtítulos.

### Construye el plan de cortes

No calcules los tiempos de corte a mano. `<skill>/scripts/cutplan.py` (solo Python y FFmpeg) encuentra las pausas, aplica tus decisiones y ajusta cada trozo conservado a fotogramas enteros, con el audio cortado en los mismos instantes. También corrige el audio que empieza más tarde que la imagen. Trabaja en una carpeta build dentro de la carpeta del proyecto:

1. Escribe las decisiones de criterio en `cuts.json`, en segundos del original tal como los da la transcripción: `{"remove": [[12.40, 19.85, "primera toma de la intro"]], "protect": [[44.10, 44.90, "bajón dentro de una palabra"]]}`. `remove` contiene repeticiones de toma, indicaciones habladas, muletillas y tramos sin palabras. `protect` contiene rangos que el quitapausas debe dejar en paz.
2. Construye: `python -I <skill>/scripts/cutplan.py build "<original>" transcript/<nombre>.json --cuts cuts.json --speed <velocidad de my-setup.md>`. Para un ritmo natural añade `--keep-pause 0.3`. Escribe `plan.json` y lista cada tramo de 0,4 s o más sin palabras que siga en el corte.
3. Comprueba cada corte por su sonido: `<speech python> -I <skill>/scripts/cutedges.py` lee `plan.json` y lista los bordes que empiezan o terminan en mitad de un sonido (una palabra recortada), los trocitos de palabras quitadas que quedan en un borde y las astillas, con sus tiempos en el corte. Escucha los que dudes y luego `--fix plan-fixed.json` los mueve (una palabra cortada en dos se conserva entera cuando se conservó la mayor parte, y se descarta entera en caso contrario); ejecútalo otra vez sobre el plan corregido hasta que no encuentre nada, y usa ese plan desde ahí (`--plan plan-fixed.json` más abajo).
4. Haz el corte: `python -I <skill>/scripts/cutplan.py filter` escribe `cut-filter.txt` e imprime el comando de FFmpeg. Después comprueba el número de fotogramas que indica.
5. Tiempos: `cutplan.py to-source <t>` y `to-output <t>` convierten entre el corte y el original. Úsalos para cada muletilla encontrada en el corte y para cada gráfico o sonido cronometrado desde el original.
6. Tras cualquier cambio en `cuts.json`, ejecuta de nuevo `build`, `cutedges.py` y `filter`; los subtítulos y los tiempos siguen al nuevo `plan.json`.

Sus valores por defecto son los de abajo, hallados en pruebas. Cámbialos con sus opciones solo cuando falle una comprobación.

- **Repeticiones de toma:** busca cualquier sitio donde una frase se empieza de nuevo, o una indicación hablada como "vamos a repetirlo" (o lo mismo en el idioma del vídeo). Quédate solo con la mejor toma. Suele ser la última completa, pero elige la dicción más limpia. Quita las tomas fallidas y la indicación hablada.
- **Pausas:** si el usuario no quiere pausas, las frases deben encadenarse sin hueco. `cutplan.py` encuentra los tramos silenciosos por su volumen en tramos de 10 ms frente a los picos de la propia voz (silencioso significa 22 dB por debajo de ellos), lo que detecta pausas con una respiración o un clic dentro; `silencedetect` con nivel fijo dejó 48 pausas de 0,2 a 0,6 s en un corte de 4:45 (`--detector silencedetect` sigue ahí). Las palabras que caen enteras dentro de un tramo silencioso (susurros, "y ya está") no se cortan nunca como pausas. Termina un clip unos 0,05 s después de que empiece un silencio, y empieza el siguiente unos 0,1 s antes de que termine el silencio: empezar solo 0,03 s antes recortó el primer sonido de la palabra siguiente en las pruebas. Un umbral más estricto puede pillar finales suaves de palabra, como una "s" final, así que no recortes más cerca sin comprobarlo. Después confirma que no quedan huecos de 0,2 s o más. Si el usuario prefiere un ritmo natural, acorta las pausas largas a unos 0,3 s (`--keep-pause 0.3`).
- **Última palabra:** no cortes nunca la pausa tras la palabra final. Deja unos 0,5 s después de que termine, y empieza cualquier fundido de audio o fundido a la tarjeta final solo después. Mide dónde termina de verdad la palabra en la forma de onda: una palabra final se apaga despacio, Whisper la termina demasiado pronto y el cortapausas puede tratar la palabra que se apaga como silencio. Comprueba el final con una transcripción de los últimos segundos.
- **Grabaciones bajas:** si la voz es baja (alrededor de -30 LUFS o menos), -38 dB trata las palabras cortas y suaves como silencio. El detector basado en sonoridad se adapta solo a las grabaciones bajas; `--rms-below` cambia cuánto por debajo de los picos cuenta como silencio.
- **Muletillas:** si el usuario quiere quitarlas, quita todas: "eh", "mm", tarareos, "y..." alargadas y repeticiones como "y cómo... y cómo". Whisper `medium` deja fuera de la transcripción la mayoría, así que necesitan sus propias pasadas (una pasada con el modelo `small`, una de ventana corta, una comprobación de palabras demasiado largas). Lee `references/fillers.md` y ejecuta esas pasadas sobre todo el corte **antes de la primera exportación**, no después de que el usuario se queje. También cubre el detector de voz para pausas con ruido y la comprobación de la boca.
- **Ritmo:** aplica la aceleración de `my-setup.md` después de quitar pausas y muletillas. Usa `setpts=PTS/<velocidad>,fps=<fps del original>` en la imagen y `atempo=<velocidad>` en la voz, que mantiene el tono. `cutplan.py --speed` lo añade al filtro de corte, y `captions.py` y `to-output` ya dan tiempos posteriores a la aceleración. Divide cualquier otro tiempo por la velocidad, y renderiza títulos, emojis y tarjetas finales a velocidad normal.
- **Tramos silenciosos:** la detección de pausas por sí sola no basta: manipular productos, hacer swatches y el ruido de la habitación quedan por encima del umbral de silencio. `cutplan.py build` lista cada tramo de 0,4 s o más sin palabras; compruébalos también con la transcripción de muletillas y añádelos a `remove` aunque no sean silenciosos. Comprueba el vídeo terminado del mismo modo.
- **Comprueba los cortes:** después de la edición, transcribe el vídeo terminado y compáralo con la transcripción original. Una palabra que cambió en un punto de corte significa que el corte la recortó, así que ensancha ese corte y renderiza de nuevo. Una pasada de recorte también puede tratar el bajón dentro de una palabra como una pausa; protege esas palabras en el plan.
- Enséñale al usuario la lista de lo cortado si alguna decisión fue de criterio.
- **Aperturas y finales entre los que elegir:** cuando enseñes el plan de cortes, ofrece 2 o 3 maneras de abrir y de terminar, cada una con sus marcas de tiempo y una línea con el porqué, la elección habitual de la marca primero. Para abrir: directo a la frase más fuerte o al gancho, quitando un saludo lento ("hola a todos, hoy..."), o con una pregunta o una cifra de más adelante en el vídeo. Para terminar: en la llamada a la acción, o en la última frase fuerte, con la llamada a la acción en la tarjeta final. Que sea un mensaje corto, junto con la lista de cortes. Si el usuario elige el mismo tipo de apertura o final para varios vídeos, guárdalo en las notas de la marca y ofrécelo primero la próxima vez.

### Subtítulos

`<skill>/scripts/captions.py` escribe `captions.ass` a partir de la transcripción del original y `plan.json`: mueve cada palabra conservada a su tiempo en el corte, descarta las palabras quitadas y agrupa el resto en subtítulos cortos.

```
python -I <skill>/scripts/captions.py transcript/<nombre>.json --font "<fuente de la marca>" --size 64 --margin-v 520 --style outline --text-color "#FFFFFF" --outline-color "#000000" --fix fixes.json
```

Toma el aspecto de la línea `Captions:` de la marca (`--style box` para texto sobre una caja, `--upper`, `--max-chars`, `--max-words`; `--help` lista el resto). Pon en `fixes.json` las faltas del transcriptor en nombres de productos y marcas (`{"glo serum": "Glow Serum"}`), y las palabras que se quedan fuera de los subtítulos en `--skip`. **Cuando el usuario corrija una palabra, o una palabra de la transcripción esté claramente mal** (una marca, un producto, una palabra extranjera: "cupillon" por el francés "goupillon"), corrígela en `fixes.json` para este vídeo y pregunta una vez, en una línea, "¿Quieres que lo recuerde para todos los vídeos?". Si dice que sí, guárdala con `wordfixes.py add` (`references/setup.md`, Word fixes); a partir de ahí `captions.py` la aplica a todos los vídeos. También escribe `captions.json`, la lista de subtítulos con sus tiempos: úsala para cronometrar emojis, etiquetas de producto y efectos de sonido, y para comparar con la transcripción del vídeo terminado. Mira el fotograma con el subtítulo más largo, que ella nombra, y haz caso de sus líneas WARN (subtítulos demasiado breves para leerlos, demasiado rápidos o demasiado altos). Incrustarlos está en la Regla 6. **Subtítulos con palabra resaltada** (una caja del color de acento detrás de cada palabra a medida que se dice, cuando la línea `Captions:` de la marca lo dice o el usuario lo pide): añade `--remotion-props word-captions.json --accent-color "<acento>" --fps <fps>` y renderiza la plantilla `WordCaptions` en vez de incrustar `captions.ass` (`references/graphics.md`).

**Tiempos:** los tiempos de palabra de Whisper en una grabación larga se desviaban hasta 1 s alrededor de las pausas, así que los subtítulos se descuadraban. Una vez transcrita la voz cortada (la comprobación posterior al corte lo necesita de todos modos), construye los subtítulos a partir de ella: `captions.py cut-voice.json --on-cut --length <segundos>` (varios clips: lista las transcripciones y `--durations`). Sus tiempos ya son tiempos del corte. Tras una segunda pasada (`references/fillers.md`), añade `--drops drops.json`. `--two-lines 30` divide los subtítulos largos en dos, y `--dangling es` (o `en`) evita que un salto forzado deje un subtítulo terminando en "de" o "the".

## Regla 4: Divide las grabaciones de varios vídeos

Si una grabación contiene varios vídeos, divídela en archivos separados, con nombre por tema. Cada uno tiene su propia exportación final.

## Regla 5: Que se parezca a ellos

Usa solo la marca para la que es el vídeo, de `my-setup.md`. No mezcles nunca marcas: ni logo de negocio en un vídeo personal, ni usuario personal en un vídeo de negocio.

Comprueba en este orden:

1. Una skill de marca o archivos de marca para esa marca: usa esos colores, fuentes y voz.
2. La sección de la marca en `my-setup.md`.
3. Si los colores, la fuente o el estilo de subtítulos de esa marca aún no están guardados, pregunta **una vez** (dos colores, una fuente, logos, aspecto de los subtítulos, tarjeta final) y guárdalos para no volver a preguntar.
4. Si las líneas `Zooms:` o `Look:` de la marca están vacías, pregunta **una vez**, después de transcribir, con fotogramas de antes y después de su propio material: cortes secos o pequeños zooms entre planos; color, suavizado de piel, embellecimiento, blanqueado de dientes y desenfoque de fondo por defecto. Las preguntas, los niveles que enseñar y cómo guardar las respuestas: `references/brand-defaults.md`. Lo que quede en "todos los vídeos" se aplica sin volver a preguntar; "solo cuando lo pida" espera al usuario.

**Ficha de marca:** la primera vez que edites para una marca, mira su línea `Brand sheet:` en `my-setup.md`. Si está vacía o dice "not asked yet", pregunta al usuario **una vez**, junto con las preguntas de la Regla 1: "¿Quieres una ficha de marca para esta marca? Es una página que muestra tus fuentes, colores y estilos de subtítulos, útil para compartir con quien te haga gráficos." Si dice que sí, lee `references/brand-sheet.md` y constrúyela. Si dice que no, escribe `Brand sheet: not wanted (<fecha>)`. Cada vez que cambie un ajuste de marca en `my-setup.md` y la marca tenga ficha, actualiza la ficha en el mismo turno.

Si existe una carpeta llamada `B-roll kit`, o `my-setup.md` nombra una `B-roll folder:`, saca de ella el logo, las fotos y los gráficos. Las fotos y clips de producto que contiene pueden aparecer cuando quien habla nombra el producto (`references/graphics.md`, Aparición de producto desde el B-roll). Anota al principio qué imágenes de producto contiene la carpeta (pertenecen a este vídeo; una carpeta vacía significa ninguna) y escríbelas en `project.md`: la portada las usa (`references/cover.md`).

Cuando el usuario quiera tomar prestado el estilo de creadores que admira, toma prestados solo el formato, la tipografía y el ritmo. No reutilices nunca las frases, los títulos ni el material de otro creador. Para una edición "como este vídeo", mide la referencia con `pace.py` y compara la tuya después: `references/reference-style.md`.

## Regla 6: Formato y calidad

- Reels, TikTok y Shorts: vertical 9:16, 1080x1920. YouTube: horizontal 16:9, 1920x1080, o la resolución del original si es mayor.
- No escales hacia arriba. Al reencuadrar de horizontal a vertical, mantén la cara de quien habla dentro del encuadre.
- **Shorts a partir de un vídeo de YouTube** (`reframe.py`, un recorte que sigue a quien habla) y **grabaciones de pantalla** (`screen.py`: zooms sobre la acción y una composición con la pantalla encima de ti para Shorts): `references/youtube.md`.
- **Exportación final** (lo que ve el espectador), siempre:

```
-c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -ac 2 -c:a aac -b:a 320k -movflags +faststart
```

  y termina la cadena de filtros de la imagen con `setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709`
  (después de `format=yuv420p`). Sin etiquetas de color, algunos reproductores adivinan y las caras se ven más oscuras y rojizas. FFmpeg 7 y posteriores toman las etiquetas de los fotogramas e ignoran las opciones `-color_*`, así que ahí es el filtro el que etiqueta el archivo; las opciones cubren las versiones anteriores. `checkexport.py` avisa cuando faltan.

- **Rehacer un cambio:** salta los pasos cuyas entradas no cambiaron y mira un tramo sin un render completo: `references/render-cache.md` (`stage.py`, `section.py`). La exportación final se hace siempre completa.
- **Renders intermedios** (la edición limpia, `retouched.mp4`, cortes de prueba, renders de comprobación, cualquier cosa que se reconvierta después): usa la línea del codificador de 8 bits guardada en `my-setup.md`. Un codificador por hardware suele ser varias veces más rápido con la misma calidad. Si falla, usa la línea de reserva de ahí y dilo.
- **Originales de 10 bits** (ProRes, Log, HDR; comprueba `pix_fmt` con `ffprobe`, p. ej. `yuv422p10le`) deben seguir en 10 bits en los renders intermedios hasta que se conviertan y se corrijan de color, o los degradados forman bandas. Usa la línea de 10 bits de `my-setup.md`. ProRes 4K se decodifica despacio en la CPU (aproximadamente en tiempo real en un portátil) y ocupa unos 6 GB por minuto, así que comprueba antes el espacio libre en disco.

**El material en Log** se ve gris y plano hasta que se convierte con la LUT del fabricante de la cámara. Los archivos Log a menudo no llevan ninguna etiqueta que diga "Log": un archivo de 10 bits (`yuv422p10le`) con primarios `bt2020` y `color_transfer=unknown`, o cualquier material que se vea lavado, puede ser Log. Lee `references/log.md` antes de tocarlo: cubre cómo distinguir Log de HDR, convertir antes a una copia ligera, la cadena de filtros exacta y por qué el Log no recibe ninguna corrección de color extra.

- Los móviles guardan el vídeo vertical como horizontal con metadatos de rotación; FFmpeg rota por su cuenta (un archivo de 3840x2160 puede salir como 2160x3840).

Superpón los logos transparentes en RGB (`format=rgba` en ambas entradas, luego `overlay=x:y:format=rgb`), o aparece una caja tenue alrededor del logo. Después convierte a `format=yuv420p` antes del filtro `ass`, o los subtítulos salen lavados.

Mantén la frecuencia de fotogramas del original y haz los cortes con recodificación para que caigan exactos. Los móviles y los grabadores de pantalla guardan una frecuencia variable: `cutplan.py` corta sobre una constante y dice cuál; usa esa a partir de ahí.

Incrusta los subtítulos desde un archivo `.ass`. Ejecuta FFmpeg desde la carpeta que lo contiene y usa un nombre de archivo relativo (`-vf ass=captions.ass:fontsdir=fonts`), porque las rutas de Windows rompen ese filtro. Copia los archivos de fuente de la marca en esa carpeta `fonts`. Un nombre de fuente equivocado vuelve a Arial en silencio, así que comprueba las líneas `fontselect` con `-v verbose`. En vídeo vertical, TikTok, Reels y Shorts tapan la parte de abajo, una columna a la derecha y una franja arriba con sus botones y textos: comprueba cada exportación vertical con `python -I <skill>/scripts/safezones.py <exportación> --ass captions.ass [--box "<nombre>:x,y,an,al"]` (añade una caja para el título, las etiquetas de producto y el usuario), mira `safezones.png` y mueve lo que avise.

## Regla 7: Limpia y nivela cada voz

- **Mide cada grabación original** antes de cortar, mientras aún tiene sus pausas: `python -I <skill>/scripts/voice/clean_voice.py measure <original>` (cualquier Python con numpy; sirve el entorno `speech`). Da el nivel de ruido de fondo, cualquier zumbido de red eléctrica y una intensidad sugerida: ninguna, ligera o fuerte.
- **Limpia** cuando la línea `Voice cleaning:` de la marca lo diga, cuando la medición lo sugiera o cuando el usuario lo pida. Lee antes `references/sound.md`: tiene la pregunta que se hace una vez por marca, el orden (después de cortes y aceleración, antes de nivelar) y las comprobaciones.
- **Nivela** la voz con el objetivo de sonoridad de la marca en `my-setup.md` (por defecto `loudnorm=I=-14:TP=-1:LRA=11` para vídeo social, dos pasadas para mayor precisión) y verifica con `ebur128`. Si un vídeo mezcla voces (una voz de IA y el usuario, un entrevistador fuera de cámara), nivela cada una por separado como describe `references/sound.md`, y no cortes nunca las pausas de una voz fuera de cámara como si fueran silencio.
- **Efectos de sonido** (pop, whoosh, destello, caja registradora) se añaden cuando el usuario lo pide, después de limpiar y nivelar: `references/sound.md`.
- No puedes oír el resultado. Pide al usuario que escuche el primer vídeo limpiado o mezclado y te diga cómo suena.

## Regla 8: Arregla el material oscuro o con grano, y sé sincero

Mide el brillo con `signalstats` (`YAVG` medio). Si el material está demasiado oscuro o con grano, arréglalo con `eq` para la exposición y `hqdn3d` o `nlmeans` para el grano. Después dile claramente al usuario cuánto ha mejorado, y dile si necesita volver a grabar. No digas que el material está bien cuando no lo está.

Aplica la elección de color de las líneas `Look:` de la marca en el render limpio. Si el usuario encuentra apagado el material normal, la causa suele ser la luz de interior sin corregir, no el retoque ni el desenfoque. Ofrece una corrección suave (`eq=contrast=1.06:saturation=1.15:gamma=1.02`) en el render limpio y enseña un fotograma de antes y después. Una saturación más fuerte (x1,25) volvió la piel naranja-rojiza en las pruebas.

**Balance de blancos, medido, no juzgado a ojo** (`balance.py`; con el realce de color de la marca, ofrece primero la mitad de la corrección), **una parte en blanco y negro** (`mono.py`) y **un acercamiento lento a la cara** en una frase clave (`pushin.py`, uno o dos por vídeo): `references/look.md`. El blanco y negro y el acercamiento van primero en la cadena de imagen del paso 9, sobre `retouched.mp4`, nunca en `clean.mp4`. Enseña al usuario un fotograma de comprobación y aplica solo lo que elija; nunca "corrijas" un aspecto que el usuario hizo a propósito.

## Regla 9: Retoque, desenfoque de fondo y extras

Todo esto se ejecuta cuando los ajustes de la marca en `my-setup.md` dicen "cada vídeo", o cuando el usuario lo pide. Cada uno tiene su propio archivo de referencia con los pasos, los niveles probados y las comprobaciones. Léelo antes de empezar.

- **Suavizado de piel, embellecido ligero y blanqueado de dientes:** máscaras que siguen la cara sobre `clean.mp4`, por debajo del texto para que el texto siga nítido. Incluye el primer plano más cerrado en los fotogramas de antes y después: una cara cortada por el borde del encuadre necesita la solución de borde descrita en `references/retouch.md`.
- **Desenfoque de fondo:** una máscara que mantiene nítidos a quien habla y los productos que sostiene. Ofrécelo antes que cualquier petición de sustituir un fondo, que es mucho más lento y falla con objetos en movimiento. Primero ejecuta `retouch/blurcheck.py`: cuando el fondo ya está desenfocado (modo Cine o Retrato, un objetivo muy abierto), no añadas más, y comprueba que ese modo no desenfocó los productos que se sostienen. `references/retouch.md`.
- **Pixelar las caras de otras personas** (transeúntes, clientes, gente que pasa, niños): ofrécelo siempre que en el material salga alguien además de quien habla, y siempre que el usuario diga que alguien no debe reconocerse. `retouch/pixelfaces.py`: escanear, mirar la hoja con el usuario, construir y verificar, como en `references/retouch.md`. Hazlo sobre la imagen retocada, antes de zooms, gráficos, portadas y subtítulos, y saca cada vista previa y fotograma de portada del vídeo pixelado, nunca del original. Nunca decidas tú solo quién es quien habla cuando el escaneo avisa de que otra pista es tan grande como la suya. Di claramente lo que no puede hacer: las voces, las etiquetas con nombre y las matrículas se quedan, y una cara pequeña, de lado o girada puede escaparse.
- **Página web, cifras, antes y después, lista** en vídeos educativos: `scripts/overlays.py` con las plantillas `BrowserPage`, `StatTiles`, `BeforeAfter`, `Checklist`, `ProgressSteps`, `LowerThird`, `QuoteCard`, `Countdown`, `ProgressRing`, `BarChart`, `KeyPhrase`, `SubscribeReminder`, `ChapterTitle`, `Notifications` y `PictureInPicture`, `references/graphics.md`. Mientras editas, busca en la transcripción los momentos en que encaja cada uno (un número de cosas anunciado, un proceso contado en orden, un nombre y un cargo, una cita, una cuenta atrás, un porcentaje, cifras comparadas, una frase recalcada, una petición de suscribirse, una parte nueva, cosas que llegan una tras otra, una imagen de la que se habla): `references/graphics.md` dice qué gráfico va con cada momento. Ofrécelos con el tiempo y la frase.
- **Tarjetas de herramientas, una ventana de chat de IA y explicaciones animadas** en vídeos sobre IA o sobre cómo funciona algo: `scripts/toolcards.py`, `scripts/chatwindow.py` y `scripts/explainer.py` con las plantillas `ToolCard`, `ChatWindow` y `Explainer`, `references/graphics.md`.
- **Letras detrás de ti** (palabras grandes en el fondo con quien habla delante): `scripts/behindtext.py`, con la máscara del desenfoque de fondo, `references/graphics.md`.
- **Órbita** (productos, logos, emojis o palabras que giran alrededor de quien habla): `scripts/orbit.py`, la misma máscara y el mismo archivo.
- **Título animado, etiqueta de producto, emojis:** `references/graphics.md`. No adivines nunca un precio, y no pidas al usuario archivos de emojis. **Para el título, ofrece 2 o 3 redacciones** (el gancho en pantalla, de menos de unas 6 palabras), cada una con una línea sobre por qué funciona (una promesa, una pregunta, una cifra), la que encaje con la voz de la marca primero, y usa la que elijan. Si el usuario ya dio el texto, úsalo y no ofrezcas otros.
- **Efectos de sonido:** `references/sound.md`. No pidas al usuario archivos de sonido.

Enseña fotogramas de antes y después del propio vídeo del usuario antes de un render completo de cualquiera de estos: las máscaras de un vídeo entero tardan mucho en construirse.

**Elige la portada durante la edición,** una vez que existan `retouched.mp4` (o `clean.mp4` sin retoque) y los cortes estén cerrados, mientras el usuario aún está mirando el vídeo: extrae 2 o 3 fotogramas candidatos nítidos de material que sobreviva a los cortes (ojos abiertos, una expresión clara, aire alrededor de la cara), enséñalos con sus tiempos y deja que el usuario elija o nombre un momento. Guarda la elección en `project.md` (Choices and approvals) y conserva el fotograma. La Regla 11 solo añade entonces el título y los productos a ese fotograma. Detalle en `references/cover.md`.

## Regla 10: Busca estos problemas en cada edición

- **Finales:** no cortes a la tarjeta final justo después de la última palabra; resulta brusco. Mantén a quien habla unos 0,5 s después de la última palabra, luego funde la imagen al color de fondo de la tarjeta final durante los últimos 8 fotogramas (`fade=t=out:...:color=<color de la tarjeta final>` antes de los subtítulos), y funde la voz a silencio durante los últimos 0,25 s.
- **Zooms solo donde hay sitio:** si la marca alterna planos completos con zooms de énfasis (por ejemplo 1,00 y 1,08), comprueba cada plano con los puntos de referencia de la cara antes de elegir zooms. En un encuadre cerrado un zoom de énfasis puede cortar la parte superior de la cabeza. Estima la parte superior de la cabeza como el punto de la frente (10) menos 0,45 de la altura de la cara, para dejar sitio al pelo. Tras el recorte del zoom debe quedar al menos a 60 px del borde superior del encuadre, y la barbilla debe quedar por encima de la zona de subtítulos. Si un plano no lo cumple, déjalo en 1,00. Si la mayoría de los planos no lo cumplen (una grabación en primer plano), no uses zooms en ese vídeo, solo cortes secos, y díselo al usuario. Comprueba un fotograma de cada plano con zoom antes de exportar.
- **Vídeo en espejo:** los clips de la cámara frontal pueden venir volteados. Si los logos o el texto se leen al revés, usa `hflip`.
- **Rotación:** comprueba los datos de rotación con `ffprobe` antes de llamar horizontal a un clip.
- **Frecuencia de muestreo del audio:** léela con `ffprobe` antes de cortar por número de muestra; puede no ser 48 kHz. Dile al usuario si es baja, porque la voz puede sonar apagada.
- **Audio que empieza tarde:** comprueba el `start_time` de cada flujo con `ffprobe`. Algunos archivos de móvil y de apps de cámara empiezan el audio un poco después del vídeo (0,056 s en una grabación de iPhone). Un wav extraído de él empieza en 0, así que los tiempos medidos sobre él van adelantados respecto a la imagen en esa cantidad. `cutplan.py` lo corrige; en un corte hecho de otra manera, suma a mano el tiempo de inicio del audio, o los labios se desincronizan.
- **Corta sobre la cuadrícula de fotogramas:** redondea cada segmento conservado a fotogramas enteros, y corta el audio exactamente en esos tiempos de fotograma. Si no, cada unión redondea de forma distinta y la imagen y el sonido se separan tras muchos cortes. `cutplan.py` lo hace. Comprueba que el vídeo terminado y la voz tengan la misma duración.
- **Whisper puede perder palabras:** una frase puede empezar más tarde de lo que muestran sus marcas de tiempo. La revisión del vídeo terminado (Regla 3) lo encuentra, y `silencedetect` o una forma de onda muestran el punto de corte exacto.
- **Muxing:** no uses `-shortest` al unir vídeo y audio terminados de la misma duración; puede perder los últimos fotogramas. Comprueba que `nb_frames` coincide con el número esperado.
- **Títulos y subtítulos:** mantén el título fuera de la cara de quien habla (`faceclear.py` lo mide: `references/graphics.md`, Check). Cuando la cara llena la parte superior del encuadre, pon el título sobre la ropa, debajo de los subtítulos, y los emojis en el fondo junto a la cabeza.
- **Reordenar y quitar frases:** es una decisión de criterio, así que enséñala antes en el storyboard para su aprobación.
- **Reels de más de 3 minutos, y cambios tras exportar que solo quitan frases:** `references/after-export.md`. No reconstruyas nunca las máscaras ni vuelvas a retocar por un cambio que solo quita frases.

## Regla 11: Termina así

Antes de informar, comprueba la exportación con `ffprobe` (resolución, duración, audio presente) y mira unos cuantos fotogramas extraídos, incluido uno con subtítulos.

**Comprueba la exportación antes de decir que está hecha:** `<speech python> -I <skill>/scripts/checkexport.py <exportación>`. Falla con fotogramas negros en medio, un destello de un solo fotograma (un fotograma suelto que dejó un corte) e imagen y sonido de distinta duración, y avisa de silencio digital (sonido cortado) y de etiquetas de color que faltan. Ante un FAIL, arréglalo y exporta de nuevo; no entregues nunca un FAIL. Después comprueba la apertura: `<speech python> -I <skill>/scripts/hookcheck.py <exportación> --captions captions.json [--sfx-mix sfx-mix.txt] [--title-at <s>]` falla con un primer fotograma negro o una primera palabra recortada, avisa de silencio antes de la primera palabra, de un efecto sobre ella, o de que no hay nada escrito en pantalla en los primeros 1,5 s, e imprime las palabras de los primeros 3 segundos: pregunta al usuario si son la promesa o la pregunta. Para un corte hecho a partir de material en bruto, transcribe también el sonido de la exportación y añade `--expect <la transcripción de la voz cortada> --heard <la de la exportación>`: lista las palabras recortadas en un corte. Dile al usuario los avisos en una línea.

**Las dos comprobaciones en un solo comando, con un ciclo de arreglos:** `<speech python> -I <skill>/scripts/finalcheck.py <exportación> --captions captions.json [--sfx-mix …] [--title-at …]` ejecuta `checkexport.py` y `hookcheck.py`, indica qué arreglar en cada hallazgo y cuenta las rondas. Salida 1: arregla, exporta de nuevo y vuélvelo a ejecutar. Salida 2 (los mismos fallos tres veces): para, dile al usuario qué falla y qué se probó, y pregunta. Salida 0: cuéntale al usuario los avisos en una línea.

**La edición en cifras:** ejecuta `python -I <skill>/scripts/editreport.py <original> <exportación>` desde la carpeta build (lee ahí `plan.json`, `cuts.json` y `drops.json`). Guarda `<nombre de la exportación>-report.txt` junto a la exportación e imprime la duración antes y después con cuánto se quitó, los trozos conservados, las repeticiones y muletillas quitadas, las pausas que quedan y la más larga, la sonoridad y el pico real, y el tamaño de imagen, la frecuencia de fotogramas y el número de fotogramas. Dale estas cifras al usuario en pocas líneas, en su idioma: muestran lo que se hizo mejor que un "ahora está mejor". Si una cifra no cuadra (sonoridad muy lejos del objetivo de la marca, una pausa que debió desaparecer), arréglalo antes de informar.

Después haz un paquete listo para publicar por cada vídeo terminado. Guárdalo como un `.txt` UTF-8 junto a la exportación, llamado `<nombre-del-vídeo>-post.txt`, con secciones para el texto, los hashtags, el archivo de vídeo, el archivo de portada y las notas antes de publicar. No sobrescribas nunca un archivo existente. En el chat, da la ruta del archivo en vez de repetir el texto. El paquete incluye:

- **Texto:** escribe 2 o 3 versiones con tonos distintos (por ejemplo directo, una pregunta, una historia corta), cada una con su etiqueta, la que encaje con la voz de la marca primero, para que el usuario elija sin tener que volver a preguntar. Cada una en el idioma del vídeo y con la voz de la marca (Regla 5), 1 a 3 líneas cortas. Abre con el gancho, termina con la acción de la Regla 1, pregunta 3. Usa solo hechos del vídeo, y no reutilices frases de otro creador. Añade los datos de contacto si la tarjeta final de la marca los tiene. Si el usuario dice que solo quiere una, escribe una y anótalo en `my-setup.md`.
- **Hashtags:** los hashtags más populares para el nicho de la marca y el tema de este vídeo. La popularidad cambia de un mes a otro, así que no los elijas de memoria: búscalos, salvo que la lista guardada sea reciente (abajo).
  - **Reutiliza una lista reciente** cuando la línea `Niche and hashtags:` de la marca se comprobó hace 7 días o menos y el nicho y el tema son los mismos; si no, búscalos. Cómo buscar, elegir, contar y guardarlos, y qué escribir sin acceso a la web: `references/posting.md`.
- **Portada:** usa el fotograma que eligió el usuario durante la edición (si no se eligió ninguno, elige un fotograma nítido con el título legible y los ojos de quien habla abiertos) y guárdalo como `<nombre-del-vídeo>-cover.png`. No sobrescribas nunca un archivo existente. Para Reels y TikTok, comprueba que el texto principal queda en el centro para sobrevivir al recorte del perfil. Si la línea `Cover:` de la marca dice con productos, o el usuario lo pide, constrúyela como en `references/cover.md`.
- **Capítulos y miniatura (YouTube, vídeos horizontales):** capítulos para vídeos de unos 3 minutos o más (`chapters.py`, también incrustados en la exportación) y una miniatura con la cara y de 2 a 4 palabras enormes (ofrece antes dos o tres opciones de palabras): `references/youtube.md`.
- **Recordatorio:** el usuario puede añadir un sonido de moda en la app, y debe mantenerlo bajo la voz. Señala cualquier cosa que el vídeo prometa, como un vídeo de continuación.

### Portada con productos

Una portada con quien habla, el título y fotos de los productos mostrados en el vídeo. Lee `references/cover.md` antes de hacer una: tiene las preguntas que se hacen una vez por marca, de dónde sacar las fotos de producto, la comprobación del recorte y las reglas de composición.

No publiques nunca por el usuario. Dile dónde está guardado el archivo y recuérdale que lo vea una vez antes de publicar. Él es el director.
