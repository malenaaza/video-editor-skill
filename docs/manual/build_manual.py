"""Builds the user manual for the video-editor plugin, in English (docs/video-editor-manual.pdf) and in Spanish
(docs/video-editor-manual.es.pdf).

  python docs/manual/build_manual.py            (needs reportlab: pip install reportlab)

Every text in the story below is written as L("English", "Spanish"), side by side, so the two stay in step: when you change
one, change the other. Spanish is Spain Spanish, in the same words as README.es.md and docs/es/SKILL.es.md.

Written for the people who use the skill (creators), not for people who change it. The version on the cover is read from
plugins/video-editor/skills/video-editor/VERSION: build it again when a release changes what the manual says.
Only built-in PDF fonts are used, so it builds the same on Windows, macOS and Linux.
"""
import datetime
import os

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, Image, KeepTogether, NextPageTemplate, PageBreak,
                                PageTemplate, Paragraph, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
VERSION = open(os.path.join(REPO, "plugins", "video-editor", "skills", "video-editor", "VERSION"), encoding="utf-8").read().strip()
OUTS = {"en": os.path.join(REPO, "docs", "video-editor-manual.pdf"), "es": os.path.join(REPO, "docs", "video-editor-manual.es.pdf")}
LANG = "en"
MONTHS = {"en": ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
          "es": ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]}


def L(en, es):
    """The text in the language being built."""
    return es if LANG == "es" else en

INK = colors.HexColor("#1d1b18")
MUTE = colors.HexColor("#6f6a62")
ACCENT = colors.HexColor("#0f6b5c")
SOFT = colors.HexColor("#eef5f3")
SAND = colors.HexColor("#f6f4ef")
LINE = colors.HexColor("#d9d4c8")
WARN = colors.HexColor("#fff4e0")
WARN_LINE = colors.HexColor("#e0a84a")

body = ParagraphStyle("body", fontName="Helvetica", fontSize=10, leading=14.2, textColor=INK, spaceAfter=6, alignment=TA_LEFT)
small = ParagraphStyle("small", parent=body, fontSize=8.6, leading=11.6, textColor=MUTE, spaceAfter=0)
h1 = ParagraphStyle("h1", parent=body, fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=ACCENT, spaceBefore=14, spaceAfter=10, keepWithNext=1)
h1plain = ParagraphStyle("h1plain", parent=h1, spaceBefore=0)   # not listed in the contents
h2 = ParagraphStyle("h2", parent=body, fontName="Helvetica-Bold", fontSize=12.5, leading=16, textColor=INK, spaceBefore=10, spaceAfter=4, keepWithNext=1)
cell = ParagraphStyle("cell", parent=body, fontSize=9.2, leading=12.4, spaceAfter=0)
cellb = ParagraphStyle("cellb", parent=cell, fontName="Helvetica-Bold")
code = ParagraphStyle("code", parent=body, fontName="Courier", fontSize=9, leading=12, backColor=SAND, borderPadding=(5, 6, 5, 6),
                      spaceBefore=4, spaceAfter=10, leftIndent=4, rightIndent=4)
bullet = ParagraphStyle("bullet", parent=body, leftIndent=14, bulletIndent=3, spaceAfter=3)
title = ParagraphStyle("title", parent=body, fontName="Helvetica-Bold", fontSize=34, leading=38, textColor=INK, spaceAfter=10)
subtitle = ParagraphStyle("subtitle", parent=body, fontSize=14, leading=19, textColor=MUTE, spaceAfter=4)
toc1 = ParagraphStyle("toc1", parent=body, fontSize=10.5, leading=17, leftIndent=0)


def P(text, style=body):
    return Paragraph(text, style)


def B(items):
    return [Paragraph(t, bullet, bulletText="•") for t in items]


def C(text):
    """A command or an example to type, set in a grey box."""
    return Paragraph(text.replace("\n", "<br/>").replace(" ", "&nbsp;"), code)


def box(title_text, lines, fill=SOFT, edge=ACCENT):
    inner = [Paragraph(f"<b>{title_text}</b>", cell)] + [Paragraph(t, cell) for t in lines]
    t = Table([[inner]], colWidths=[170 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), fill), ("LINEBEFORE", (0, 0), (0, -1), 3, edge),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                           ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    return KeepTogether([t, Spacer(1, 8)])


def note(title_text, lines):
    return box(title_text, lines, WARN, WARN_LINE)


def grid(rows, widths, head=True):
    data = [[Paragraph(c, cellb if (head and i == 0) else cell) if isinstance(c, str) else c for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1 if head else 0)
    style = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.5, LINE),
             ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
             ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6)]
    if head:
        style += [("BACKGROUND", (0, 0), (-1, 0), SOFT), ("LINEBELOW", (0, 0), (-1, 0), 1, ACCENT)]
    t.setStyle(TableStyle(style))
    return [t, Spacer(1, 8)]


class Manual(BaseDocTemplate):
    def __init__(self, path):
        super().__init__(path, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=20 * mm, bottomMargin=20 * mm,
                         title=L("Video Editor for Creators: User manual", "Video Editor for Creators: Manual de usuario"),
                         author="malenaaza", subject=L(f"User manual for version {VERSION}", f"Manual de usuario de la versión {VERSION}"),
                         lang=LANG)
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="f")
        self.addPageTemplates([PageTemplate(id="cover", frames=[frame]),
                               PageTemplate(id="page", frames=[frame], onPage=self.footer)])

    def footer(self, canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(MUTE)
        canvas.drawString(20 * mm, 11 * mm, L(f"Video Editor for Creators · user manual · version {VERSION}", f"Video Editor for Creators · manual de usuario · versión {VERSION}"))
        canvas.drawRightString(A4[0] - 20 * mm, 11 * mm, str(doc.page))
        canvas.restoreState()

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name == "h1":
            text = flowable.getPlainText()
            key = f"h{self.page}-{abs(hash(text)) % 100000}"
            self.canv.bookmarkPage(key)
            self.notify("TOCEntry", (0, text, self.page, key))


def story():
    s = []
    mono = lambda t: f"<font name='Courier'>{t}</font>"
    # ------------------------------------------------------------------ cover
    today = datetime.date.today()
    month = MONTHS[LANG][today.month - 1]
    s += [Spacer(1, 55 * mm), P("Video Editor<br/>for Creators", title),
          P(L("User manual", "Manual de usuario"), ParagraphStyle("t2", parent=subtitle, fontName="Helvetica-Bold", textColor=ACCENT, fontSize=17)),
          Spacer(1, 6 * mm),
          P(L("Edit talking-head Reels, TikToks, Shorts and YouTube videos on your own computer, or make videos without filming, "
              "with Claude doing the work and you making every decision.",
              "Edita en tu propio ordenador Reels, TikToks, Shorts y vídeos de YouTube en los que hablas a cámara: Claude hace "
              "el trabajo y tú tomas todas las decisiones. También puede hacer vídeos que no grabas."), subtitle),
          Spacer(1, 70 * mm),
          P(L(f"Version {VERSION} · {month} {today.year}", f"Versión {VERSION} · {month} de {today.year}"), small),
          P("github.com/malenaaza/video-editor-skill", small)]
    s += [NextPageTemplate("page"), PageBreak()]

    toc = TableOfContents()
    toc.levelStyles = [toc1]
    s += [P(L("Contents", "Contenido"), h1plain), toc, Spacer(1, 8),
          box(L("New in version ", "Novedades de la versión ") + VERSION, [
              L("<b>You in a spy film</b>: helicopter, lasers, countdown, mask, fuse · <b>two skills in one install</b>, for videos you film and Reels from your photos · <b>you as a paper doll</b>, your real face on a small drawn body, walking, driving, in a lift or on a red carpet · a <b>Reel from six pictures and your voice</b> · <b>screens floating out of your laptop</b> · <b>things circling you</b> (the orbit effect), or your cut-out circling a globe · your look <b>changes on a finger snap</b> · <b>open on the result, then rewind</b> · <b>freeze</b> with your name popping in · <b>clones</b> of you · <b>AI clips made on your own computer</b> with ComfyUI, for free and optional · retouch masks "
                "<b>faster</b>, the same to the pixel · "
                "A <b>storyboard</b> you approve scene by scene, as a table or a page you open in your browser · editing "
                "<b>like another video</b>, with the pace measured · <b>quicker changes</b>: only what changed is redone, and you can "
                "preview one stretch · the slow <b>retouch step comes last</b> · one <b>export check</b> that names what to fix · "
                "retouch masks built on <b>several cores</b> · graphics, emojis and sound effects placed <b>on the exact word</b> they belong to · "
                "<b>notes on a stretch</b> of the video (change, cut, keep, question) · graphics <b>checked against your face</b> · <b>you as a cut-out sticker presenter</b>, made from photos, with soft sound effects · short voice lines.",
                "<b>Tú en una película de espías</b>: helicóptero, láseres, cuenta atrás, máscara, mecha · <b>dos skills en una instalación</b>, para vídeos que grabas y Reels con tus fotos · <b>tú en muñeca de papel</b>, tu cara real sobre un cuerpo pequeño dibujado, andando, conduciendo, en un ascensor o en una alfombra roja · un <b>Reel con seis imágenes tuyas y tu voz</b> · <b>pantallas que salen flotando de tu portátil</b> · <b>cosas que giran a tu alrededor</b> (el efecto órbita), o tu recorte girando alrededor de un globo · tu look <b>cambia con un chasquido de dedos</b> · <b>abrir con el resultado y rebobinar</b> · la imagen se <b>congela</b> y aparece tu nombre · <b>clones</b> tuyos · <b>Clips de IA hechos en tu propio ordenador</b> con ComfyUI, gratis y opcional · máscaras de retoque "
                "<b>más rápidas</b>, idénticas al píxel · "
                "Un <b>storyboard</b> que apruebas escena por escena, como tabla o como una página que abres en el navegador · editar "
                "<b>como otro vídeo</b>, midiendo su ritmo · <b>cambios más rápidos</b>: solo se rehace lo que cambió, y puedes ver "
                "una vista previa de un tramo · el <b>retoque, que es lo más lento, va al final</b> · una <b>comprobación de la "
                "exportación</b> que indica qué arreglar · máscaras de retoque construidas en <b>varios núcleos</b> · gráficos, emojis y "
                "efectos de sonido colocados en <b>la palabra exacta</b> a la que pertenecen · <b>notas sobre un tramo</b> del vídeo "
                "(cambiar, cortar, mantener, preguntar) · gráficos <b>comprobados contra tu cara</b> · <b>tú como presentadora recortada</b>, tipo pegatina, hecha a partir de fotos, con efectos de sonido suaves · líneas de voz cortas."),
              L("These are the newest parts. They have been tested on sample clips, not yet on many real edits. If one feels awkward, "
                "tell Claude: it logs the problem and offers to report it (chapter 11).",
                "Son las partes más nuevas. Se han probado con clips de muestra, todavía no con muchas ediciones reales. Si alguna "
                "te resulta incómoda, díselo a Claude: anota el problema y te ofrece avisar a quien creó la skill (capítulo 11).")]),
          PageBreak()]

    # ------------------------------------------------------------------ 1
    s += [P(L("1. What it is", "1. Qué es"), h1),
          P(L("Video Editor is a plugin for Claude Code. You give it a recording of yourself talking to the camera and say what the "
              "video is for. It cuts out the retakes, pauses and filler words, adds captions and graphics in your brand's style, "
              "cleans the sound, softens skin if you want that, and gives you a finished video plus a ready-to-post pack "
              "(caption, hashtags and cover). It also makes videos you don't film: Reels from "
              "a few pictures of you and your voice. It installs two skills, <b>video-editor</b> (videos you film) and <b>photo-reels</b> (Reels "
              "from pictures of you), and Claude picks the right one from what you ask.",
              "Video Editor es un plugin para Claude Code. Le das una grabación en la que hablas a cámara y le dices para qué es el "
              "vídeo. Quita las repeticiones de toma, las pausas y las muletillas, añade subtítulos y gráficos con el estilo de tu "
              "marca, limpia el sonido, suaviza la piel si quieres, y te entrega el vídeo terminado más un paquete listo para "
              "publicar (texto, hashtags y portada). También hace vídeos que no grabas: Reels a partir de unas "
              "pocas fotos tuyas y tu voz. Instala dos skills, <b>video-editor</b> (vídeos que grabas) y <b>photo-reels</b> (Reels con fotos "
              "tuyas), y Claude elige la adecuada según lo que pidas.")),
          P(L("<b>You are the director.</b> Claude makes the cuts and the suggestions; you make the final call. Nothing is exported "
              "until you have seen the plan, and your original file is never touched.",
              "<b>Tú diriges.</b> Claude hace los cortes y las sugerencias; la decisión final es tuya. No se exporta nada hasta que "
              "has visto el plan, y tu archivo original no se toca nunca.")),
          P(L("<b>It all happens on your computer.</b> Your videos, audio, transcripts and exports are processed and saved on your own "
              "machine, in a folder you choose. Nothing is sent to the author, who runs no server. (What you type to Claude goes "
              "through Claude itself, under Anthropic's terms.)",
              "<b>Todo ocurre en tu ordenador.</b> Tus vídeos, el audio, las transcripciones y las exportaciones se procesan y se "
              "guardan en tu propio equipo, en una carpeta que eliges tú. No se envía nada a quien creó la skill, que no tiene "
              "ningún servidor. (Lo que escribes a Claude pasa por el propio Claude, con las condiciones de Anthropic.)")),
          P(L("What you need", "Qué necesitas"), h2)]
    s += B([L("<b>Claude Code</b>: the terminal, an IDE extension, or the Code tab in the Claude desktop app. It does not work in a "
              "regular Claude.ai chat, because it needs to reach your files and your installed tools.",
              "<b>Claude Code</b>: el terminal, una extensión para un editor de código, o la pestaña Code de la aplicación de "
              "escritorio de Claude. No funciona en un chat normal de Claude.ai, porque necesita llegar a tus archivos y a las "
              "herramientas instaladas."),
            L("A computer with room for video: working files can be large. A laptop works, but plug it in for long jobs.",
              "Un ordenador con espacio para vídeo: los archivos de trabajo pueden ser grandes. Un portátil sirve, pero conéctalo "
              "a la corriente en los trabajos largos."),
            L("A little time the first time: Claude checks your computer and installs what is missing, with your OK.",
              "Un poco de tiempo la primera vez: Claude revisa tu ordenador e instala lo que falte, con tu permiso.")])
    s += [P(L("Who does what", "Quién hace qué"), h2)]
    s += grid([[L("You", "Tú"), "Claude"],
               [L("Say what you want, in your own words and your own language", "Dices lo que quieres, con tus palabras y en tu idioma"),
                L("Answers in your language and asks only what it can't work out", "Responde en tu idioma y solo pregunta lo que no puede deducir")],
               [L("Decide: the cut plan, the extras, the storyboard", "Decides: el plan de cortes, los extras, el storyboard"),
                L("Suggests, with the time and the reason for each suggestion", "Sugiere, con el momento y el motivo de cada sugerencia")],
               [L("Look at the draft and the result", "Miras el borrador y el resultado"),
                L("Cuts, renders, checks, and fixes what the checks find", "Corta, renderiza, comprueba y arregla lo que las comprobaciones encuentran")],
               [L("Keep your originals", "Conservas tus originales"),
                L("Works on a copy, never on the original", "Trabaja sobre una copia, nunca sobre el original")]], [85, 85])

    # ------------------------------------------------------------------ 2
    s += [CondPageBreak(95 * mm), P(L("2. Install it", "2. Instalación"), h1),
          P(L("In Claude Code, type these two commands one after the other:", "En Claude Code, escribe estos dos comandos, uno tras otro:")),
          C("/plugin marketplace add malenaaza/video-editor-skill"),
          C("/plugin install video-editor@malenaaza"),
          P(L("Then <b>restart Claude Code</b>.",
              "Después <b>reinicia Claude Code</b>.")),
          P(L("The first time you ask for an edit, Claude runs a short setup:",
              "La primera vez que pides una edición, Claude hace una configuración breve:")),
          ]
    s += B([L("It <b>checks your computer</b>: processor, graphics card, and which video encoders really work. It picks the fastest "
              "one for working renders. The final export always uses the same high-quality setting, so the result looks the same on "
              "any computer.",
              "<b>Revisa tu ordenador</b>: procesador, tarjeta gráfica y qué codificadores de vídeo funcionan de verdad. Elige el más "
              "rápido para los renders de trabajo. La exportación final usa siempre el mismo ajuste de alta calidad, así que el "
              "resultado se ve igual en cualquier ordenador."),
            L("It <b>installs what is missing</b>, asking first: FFmpeg and yt-dlp; Python with Whisper (speech to text); for retouch, "
              "blur and the mouth check, MediaPipe and OpenCV with Google's face and hand models. Optional: Node (animated graphics), "
              "a noise-removal model, and a cutout tool for covers with products.",
              "<b>Instala lo que falte</b>, preguntando antes: FFmpeg y yt-dlp; Python con Whisper (voz a texto); para el retoque, el "
              "desenfoque y la comprobación de la boca, MediaPipe y OpenCV con los modelos de cara y manos de Google. Opcional: Node "
              "(gráficos animados), un modelo para quitar ruido y una herramienta de recorte para portadas con productos."),
            L("It <b>asks a few questions</b> it can't detect, all in one message: your cameras and whether you shoot Log, your "
              "languages, the brands or channels you make videos for, where to keep working files and finished videos, whether to "
              "remove every pause or keep a natural pace, and which country you film in (for the right frame rate under your lights).",
              "<b>Hace unas preguntas</b> que no puede detectar, todas en un mensaje: tus cámaras y si grabas en Log, tus idiomas, las "
              "marcas o canales para los que haces vídeos, dónde guardar los archivos de trabajo y los vídeos terminados, si quitar "
              "todas las pausas o mantener un ritmo natural, y en qué país grabas (para la velocidad de fotogramas adecuada con tus luces)."),
            L("It <b>creates the folders</b> for you. Nobody makes folders by hand. It checks that the work folder is not inside "
              "OneDrive, iCloud, Dropbox or Google Drive, where big videos time out.",
              "<b>Crea las carpetas</b> por ti. Nadie hace carpetas a mano. Comprueba que la carpeta de trabajo no esté dentro de "
              "OneDrive, iCloud, Dropbox o Google Drive, donde los vídeos grandes dan error por tiempo."),
            L(f"It <b>saves your answers</b> in {mono('~/.video-editor/my-setup.md')}, outside the skill, so updating "
              "never deletes them, and ends by showing what it can do.",
              f"<b>Guarda tus respuestas</b> en {mono('~/.video-editor/my-setup.md')}, fuera de la skill, para que actualizar "
              "nunca las borre, y termina enseñándote lo que sabe hacer.")])
    s += [note(L("Already installed the old way?", "¿Ya la instalaste a la antigua?"), [
        L(f"If you copied a {mono('video-editor')} folder into {mono('~/.claude/skills/')} before, say "
          "<b>\"update my video-editor skill\"</b>. Claude updates that copy, installs the plugin, backs up the old folder and removes "
          "it, so Claude does not find the skill twice. Your settings stay as they are.",
          f"Si antes copiaste una carpeta {mono('video-editor')} dentro de {mono('~/.claude/skills/')}, di "
          "<b>\"actualiza mi skill video-editor\"</b>. Claude actualiza esa copia, instala el plugin, hace una copia de seguridad de la "
          "carpeta antigua y la elimina, para que Claude no encuentre la skill dos veces. Tus ajustes se quedan como están.")])]
    s += [P(L("Log footage", "Material en Log"), h2),
          P(L("If your camera shoots Log (Apple Log, S-Log, V-Log, C-Log...), the picture looks grey and flat until it is converted with "
              "your camera maker's official LUT. You download that file yourself; Claude tells you which one and where it goes.",
              "Si tu cámara graba en Log (Apple Log, S-Log, V-Log, C-Log...), la imagen se ve gris y plana hasta que se convierte con "
              "la LUT oficial del fabricante de tu cámara. Ese archivo lo descargas tú; Claude te dice cuál es y dónde va."))]

    # ------------------------------------------------------------------ 3
    s += [CondPageBreak(170 * mm), P(L("3. Your first edit, step by step", "3. Tu primera edición, paso a paso"), h1),
          P(L("Ask in plain words. For example:", "Pídelo con palabras normales. Por ejemplo:")),
          C(L("edit this video for Reels and TikTok: ~/Videos/serum-take.mp4",
              "edita este vídeo para Reels y TikTok: ~/Videos/toma-serum.mp4")),
          P(L("A link works too: give a YouTube, Instagram or TikTok link of a video you own, and Claude downloads it first.",
              "Un enlace también sirve: dale el enlace de YouTube, Instagram o TikTok de un vídeo tuyo y Claude lo descarga primero."))]
    s += grid([[L("Step", "Paso"), L("What happens", "Qué ocurre"), L("What you do", "Qué haces tú")],
               [L("1. Questions", "1. Preguntas"),
                L("For a new brand, four questions: who the video is for, where it is going, what you want viewers to do "
                  "at the end, and clean cut or extras. If you have used the skill before, you get <b>one line</b> to confirm instead. "
                  "If the video shows your own product or skill and it isn't clear which, it asks, and names it in the video.",
                  "Para una marca nueva, cuatro preguntas: para quién es el vídeo, adónde va, qué quieres que haga quien lo vea al "
                  "final, y corte limpio o con extras. Si ya has usado la skill, recibes <b>una sola línea</b> para confirmar. Si el vídeo muestra un producto o skill tuyo y no está claro cuál, lo pregunta y lo nombra en el vídeo."),
                L("Answer, or say \"as usual\"", "Respondes, o dices \"como siempre\"")],
               [L("2. A safe copy", "2. Una copia segura"),
                L("Claude copies the original into a project folder and works only on the copy.",
                  "Claude copia el original en una carpeta de proyecto y trabaja solo sobre la copia."),
                L("Nothing", "Nada")],
               [L("3. Transcript and cuts", "3. Transcripción y cortes"),
                L("It writes every word with its time, then removes retakes, pauses, \"um\"s and held "
                  "sounds. It checks every cut by its sound, so no word is clipped in half.",
                  "Escribe cada palabra con su tiempo y quita repeticiones de toma, pausas, muletillas y sonidos alargados. "
                  "Comprueba cada corte por su sonido, para que no se corte ninguna palabra a la mitad."),
                L("Tell it if you want more or fewer pauses", "Dile si quieres más o menos pausas")],
               [L("4. Extras", "4. Extras"),
                L("It suggests 2 or 3 extras that fit <i>this</i> video, each with the moment and the reason: a "
                  "product tag where you name a product, an animated title for a strong opening line.",
                  "Sugiere 2 o 3 extras que encajan con <i>este</i> vídeo, cada uno con el momento y el motivo: una etiqueta de "
                  "producto donde nombras un producto, un título animado para una frase de apertura potente."),
                L("Pick, or say \"clean cut\"", "Eliges, o dices \"corte limpio\"")],
               [L("5. The plan", "5. El plan"),
                L("Claude shows the storyboard: scene by scene, what is said and what is on screen (chapter 5).",
                  "Claude enseña el storyboard: escena por escena, lo que se dice y lo que se ve en pantalla (capítulo 5)."),
                L("Approve scene by scene", "Apruebas escena por escena")],
               [L("6. Draft", "6. Borrador"),
                L("A draft with titles, captions and sound, <b>before</b> the slow retouch step, so you can settle the "
                  "cut and the graphics first (chapter 7).",
                  "Un borrador con títulos, subtítulos y sonido, <b>antes</b> del paso lento del retoque, para cerrar primero el "
                  "corte y los gráficos (capítulo 7)."),
                L("Watch and say what to change", "Lo ves y dices qué cambiar")],
               [L("7. Look", "7. Aspecto"),
                L("Retouch, background blur and extras you chose, if any. Then graphics, captions and sound go on.",
                  "Retoque, desenfoque de fondo y los extras que elegiste, si los hay. Después se añaden gráficos, subtítulos y sonido."),
                L("Look at the check frames", "Miras los fotogramas de comprobación")],
               [L("8. Checks and export", "8. Comprobaciones y exportación"),
                L("Claude checks the export for problems nobody would think to look for (chapter 10), "
                  "fixes what it finds, and exports.",
                  "Claude comprueba la exportación en busca de problemas en los que nadie pensaría (capítulo 10), arregla lo que "
                  "encuentra y exporta."),
                L("Watch the result", "Ves el resultado")],
               [L("9. Ready to post", "9. Listo para publicar"),
                L("A caption, hashtags and a cover image, saved with the video.", "Un texto, hashtags y una imagen de portada, guardados con el vídeo."),
                L("Pick the cover frame", "Eliges el fotograma de la portada")]],
              [33, 95, 42])
    s += [P(L("Where things go", "Dónde queda cada cosa"), h2),
          P(L("Each video gets its own folder inside your work folder. Your original stays where it was. Finished videos go to the "
              "folder you chose at setup, or next to the original, and are never overwritten: a second version is named "
              f"{mono('-v2')}, {mono('-v3')}. Inside the project folder, Claude keeps a "
              f"{mono('project.md')} that records what is done, so you can <b>stop and continue in a new "
              "conversation</b> without redoing slow work.",
              "Cada vídeo tiene su propia carpeta dentro de tu carpeta de trabajo. Tu original se queda donde estaba. Los vídeos "
              "terminados van a la carpeta que elegiste al configurar, o junto al original, y nunca se sobrescriben: una segunda "
              f"versión se llama {mono('-v2')}, {mono('-v3')}. Dentro de la carpeta del proyecto, Claude guarda un "
              f"{mono('project.md')} que anota lo que ya está hecho, así que puedes <b>parar y seguir en otra conversación</b> sin "
              "repetir trabajo lento."))]

    # ------------------------------------------------------------------ 4
    s += [CondPageBreak(150 * mm), P(L("4. What you can ask for", "4. Qué puedes pedir"), h1),
          P(L("You do not need to remember this list. Ask <b>\"what can you do?\"</b> and Claude shows a menu in your language, and before "
              "each edit it suggests what fits that video. Ask for anything by name.",
              "No hace falta que recuerdes esta lista. Pregunta <b>\"¿qué puedes hacer?\"</b> y Claude te enseña un menú en tu idioma, y "
              "antes de cada edición sugiere lo que encaja con ese vídeo. Pide cualquier cosa por su nombre."))]
    s += grid([[L("Area", "Área"), L("Examples", "Ejemplos")],
               [L("Cleaning up", "Limpieza"),
                L("Remove retakes, pauses, \"um\"s and silent stretches · 2 or 3 openings and endings to choose from · speed up "
                  "delivery slightly · split one long recording into several videos · edit several videos in one go",
                  "Quitar repeticiones de toma, pausas, muletillas y tramos en silencio · 2 o 3 aperturas y finales para elegir · "
                  "acelerar un poco el ritmo al hablar · dividir una grabación larga en varios vídeos · editar varios vídeos de una vez")],
               [L("Text and graphics", "Texto y gráficos"),
                L("Captions in your brand's style, or with each word lit up as you say it · animated title · big "
                  "letters behind you, with you in front · products, logos or emojis circling you · product name and price tag · your product's photo popping in when you name it · "
                  "animated emojis · handle and logo · end card",
                  "Subtítulos con el estilo de tu marca, o con cada palabra iluminada según la dices · título animado · letras grandes "
                  "detrás de ti, con tu imagen delante · productos, logos o emojis que giran a tu alrededor · etiqueta con el nombre y el precio del producto · la foto de tu producto que "
                  "aparece cuando lo nombras · emojis animados · tu usuario y tu logo · tarjeta final")],
               [L("Videos with no voice", "Vídeos sin voz"),
                L("Many short takes, such as \"Get Ready With Me\": each take is cut to 3 seconds at most, keeping the moment with "
                  "the most movement · the video opens with your finished look (the last take) as the hook · product names as text on "
                  "screen · you check each kept moment before the final export",
                  "Muchas tomas cortas, como \"Get Ready With Me\": cada toma se recorta a 3 segundos como máximo, quedándose con el "
                  "momento de más movimiento · el vídeo abre con tu look terminado (la última toma) como gancho · los nombres de los "
                  "productos como texto en pantalla · revisas cada momento elegido antes de la exportación final")],
               [L("Explaining things", "Para explicar"),
                L("A checklist for \"three things\" · steps for a process · a name bar · a quote card · a countdown · a "
                  "percentage on a filling ring · bars for numbers · a key phrase on a marker sweep · a subscribe button · section "
                  "titles · notifications · picture in picture · a web page, number tiles, before and after · for AI videos, tool "
                  "cards, an AI chat window and animated diagrams",
                  "Una lista de comprobación para \"tres cosas\" · pasos de un proceso · una barra con nombre y cargo · una tarjeta de "
                  "cita · una cuenta atrás · un porcentaje en un anillo que se llena · barras para comparar números · una frase clave "
                  "con trazo de rotulador · un botón de suscribirse · títulos de sección · notificaciones · imagen dentro de imagen · una "
                  "página web, tarjetas de números, antes y después · para vídeos de IA, tarjetas de herramientas, una ventana de chat de "
                  "IA y diagramas animados")],
               [L("Look", "Aspecto"),
                L("Colour boost for dull footage · white balance corrected · fixes for dark or grainy footage · skin softening · "
                  "light beautify · teeth whitening · background blur that keeps products sharp · pixelated faces of other people · a part in "
                  "black and white · a slow push in on your face · a look that changes on a finger snap · result first, then rewind · freeze with your name · clones of you · punch-in zooms · Log conversion",
                  "Realce de color para material apagado · balance de blancos corregido · arreglos para material oscuro o con grano · "
                  "suavizado de piel · embellecido ligero · blanqueado de dientes · desenfoque de fondo que mantiene nítidos los "
                  "productos · caras de otras personas pixeladas · una parte en blanco y negro · un acercamiento lento a tu cara · un look que cambia con un chasquido · el resultado primero y rebobinar · congelar con tu nombre · clones tuyos · "
                  "zooms rápidos · conversión de Log")],
               [L("Sound", "Sonido"),
                L("Background noise and hum removal · voice polish · voice leveling · sound effects (pop, whoosh, sparkle, cash register, camera shutter), "
                  "and more from a few words if you install the free Earshot tool",
                  "Quitar ruido de fondo y zumbidos · pulir la voz · nivelar la voz · efectos de sonido (pop, whoosh, destello, caja registradora, "
                  "obturador de cámara), y más a partir de unas palabras si instalas la herramienta gratuita Earshot")],
               [L("Script first", "Primero el guion"),
                L("Five video ideas with a hook each; then a script with chapters, screen recordings and Shorts marked; "
                  "after you film, it keeps the best take of each line",
                  "Cinco ideas de vídeo con un gancho cada una; después un guion con capítulos, grabaciones de pantalla y Shorts "
                  "marcados; cuando grabas, se queda con la mejor toma de cada frase")],
               ["YouTube",
                L("Shorts cut from a horizontal video that follow your face · screen recordings with smooth zooms · chapters · "
                  "thumbnails",
                  "Shorts sacados de un vídeo horizontal que siguen tu cara · grabaciones de pantalla con zooms suaves · capítulos · "
                  "miniaturas")],
               [L("Camera check", "Revisión de cámara"),
                L("Reads how each video was recorded and tells you once what to change next time: frame rate for your "
                  "country's lights, shutter, 4K, Bluetooth sound, HDR, front camera",
                  "Lee cómo se grabó cada vídeo y te dice una vez qué cambiar la próxima vez: velocidad de fotogramas para las luces de "
                  "tu país, obturador, 4K, sonido por Bluetooth, HDR, cámara frontal")],
               [L("Ready to post", "Listo para publicar"),
                L("Vertical and wide versions · a report of the edit in numbers · caption, hashtags and cover · "
                  "a cover with pictures of your products · a brand sheet",
                  "Versiones vertical y horizontal · un informe de la edición en cifras · texto, hashtags y portada · una portada con "
                  "fotos de tus productos · una ficha de marca")]], [32, 138])
    s += [P(L("Graphics land on your words", "Los gráficos caen sobre tus palabras"), h2),
          P(L("Titles, product tags, emojis, product pop-ins, zooms and sound effects are matched to the words you say, not placed by "
              "eye. Each starts a moment after its word, on an exact frame, and follows the cut if you change it. If a phrase isn't "
              "said, two graphics would be too close together, or the picture is getting busy, Claude tells you.",
              "Los títulos, las etiquetas de producto, los emojis, los productos que aparecen, los zooms y los efectos de sonido se "
              "emparejan con las palabras que dices, no se colocan a ojo. Cada uno empieza un instante después de su palabra, en un "
              "fotograma exacto, y sigue al corte si lo cambias. Si una frase no se dice, dos gráficos quedarían demasiado juntos o la "
              "imagen se está cargando, Claude te avisa.")),
          box(L("Phrases that work", "Frases que funcionan"), [
        L("\"Edit this video for Reels.\" · \"Make the title bigger.\" · \"Less blur.\" · \"Always put my logo bottom right.\" · "
          "\"Add a product tag where I say Glow Serum.\" · \"Show me the storyboard.\" · \"Edit this like this reel: (link).\" · "
          "\"What can you do?\"",
          "\"Edita este vídeo para Reels.\" · \"Haz el título más grande.\" · \"Menos desenfoque.\" · \"Pon siempre mi logo abajo a la "
          "derecha.\" · \"Añade una etiqueta de producto donde digo Glow Serum.\" · \"Enséñame el storyboard.\" · \"Edítalo como este "
          "reel: (enlace).\" · \"¿Qué puedes hacer?\"")])]

    # ------------------------------------------------------------------ 5
    s += [P(L("Script first", "Primero el guion"), h2),
          P(L("Ask for a script and say what it is for. With no topic yet, Claude suggests five ideas, each with the hook it would "
              "open with. You pick one, and Claude writes the script. For a longer video it marks chapters, screen recordings and "
              "Shorts; for a Reel or a TikTok it writes one short part, and you can pick several of the five ideas (say, three) to get one script each. It is saved in your video's folder as <b>script.md</b>, and "
              "when you film, it keeps the best take of each line.",
              "Pide un guion y di para qué es. Si todavía no tienes tema, Claude propone cinco ideas, cada una con la frase con la que "
              "empezaría. Eliges una, y Claude escribe el guion. En un vídeo largo marca capítulos, grabaciones de pantalla y Shorts; "
              "en un Reel o un TikTok escribe una sola parte corta, y puedes elegir varias de las cinco ideas (por ejemplo, tres) para tener un guion de cada una. Se guarda en la carpeta de tu vídeo como <b>script.md</b>, y al "
              "grabar se queda con la mejor toma de cada frase.")),
          P(L("<b>AI clips.</b> For what can't be filmed (a visual metaphor, a short break in a long talking stretch), the script "
              "can mark one to three AI clips, each with a prompt ready to paste into Google Flow or another generator. In the edit "
              "each one fills the screen for 4 to 8 seconds while your voice goes on, with the captions on top. If your computer "
              "has a strong NVIDIA graphics card, Claude can also make them on it for free with <b>ComfyUI</b> (optional, set up "
              "once with Claude): about 2 minutes for a 5-second clip with Wan 2.2 14B on an RTX 5060 Ti with 16 GB. Local clips "
              "come out best when the prompt names one concrete thing to film, such as a close-up of an object or a place.",
              "<b>Clips de IA.</b> Para lo que no se puede grabar (una metáfora visual, una pausa en un tramo largo hablando), el "
              "guion puede marcar de uno a tres clips de IA, cada uno con un prompt listo para pegar en Google Flow u otro "
              "generador. En la edición cada uno ocupa la pantalla de 4 a 8 segundos mientras sigue tu voz, con los subtítulos "
              "encima. Si tu ordenador tiene una tarjeta gráfica NVIDIA potente, Claude también puede hacerlos en él gratis con "
              "<b>ComfyUI</b> (opcional, se configura una vez con Claude): unos 2 minutos por clip de 5 segundos con Wan 2.2 14B "
              "en una RTX 5060 Ti de 16 GB. Los clips locales salen mejor cuando el prompt nombra una cosa concreta que grabar, "
              "como un primer plano de un objeto o un lugar.")),
          CondPageBreak(130 * mm), P(L("5. Approving the plan: the storyboard", "5. Aprobar el plan: el storyboard"), h1),
          P(L("If you ask for a storyboard, or the edit has choices you should see, Claude shows the plan scene by scene before "
              "anything is exported. A scene is one beat of the finished video, such as a sentence or a short run of sentences.",
              "Si pides un storyboard, o la edición tiene decisiones que deberías ver, Claude te enseña el plan escena por escena antes "
              "de exportar nada. Una escena es un momento del vídeo terminado, como una frase o unas pocas frases seguidas.")),
          P(L("The storyboard page", "La página del storyboard"), h2),
          P(L("Claude can also make a page you open in your browser. The draft plays in a phone frame, each scene has a picture, "
              "and you press <b>OK</b>, <b>Change</b> or <b>Watch</b> on each one. The page is in English, or in Spanish when you "
              "write to Claude in Spanish. Then press <b>Send to Claude</b>: your answer reaches "
              "the chat by itself. The picture below uses test images, not footage.",
              "Claude también puede hacer una página que abres en tu navegador. El borrador se reproduce en un marco de móvil, cada "
              "escena tiene una imagen, y en cada una pulsas <b>OK</b>, <b>Cambiar</b> o <b>Ver</b>. La página sale en español si "
              "escribes a Claude en español. Después pulsas <b>Enviar a Claude</b> y tu respuesta llega sola al chat. La imagen de abajo "
              "usa imágenes de prueba, no grabaciones.")),
          Image(os.path.join(HERE, "img", "storyboard-example-es.png" if LANG == "es" else "storyboard-example.png"),
                width=95 * mm, height=95 * mm * 1400 / 1100),
          P(L("As a table in the chat", "Como tabla en el chat"), h2)]
    s += grid([["#", L("Time", "Tiempo"), L("They say", "Dicen"), L("On screen", "En pantalla"), L("Job", "Función"), L("Status", "Estado")],
               ["1", "0.0-2.4", L("Stop doing this to your skin", "Deja de hacerle esto a tu piel"), L("Close-up, big title", "Primer plano, título grande"),
                L("hook", "gancho"), L("approved", "aprobada")],
               ["2", "2.4-9.0", L("Mistake one: using it every day", "Error uno: usarlo todos los días"),
                L("Caption highlight, a 1 badge", "Subtítulo resaltado, insignia con un 1"), L("point", "punto"), L("waiting", "esperando")],
               ["3", "9.0-12.0", L("Follow me for part two", "Sígueme para la parte dos"), L("End card", "Tarjeta final"), L("ask", "petición"),
                L("waiting", "esperando")]], [8, 20, 48, 42, 22, 30])
    s += [P(L("Each scene has a <b>job</b> (hook, point, proof, demo, turn, payoff, ask). A scene with no job is a candidate to cut. "
              "Reply in one line:",
              "Cada escena tiene una <b>función</b> (gancho, punto, prueba, demostración, giro, cierre, petición). Una escena sin "
              "función es candidata a cortarse. Responde en una línea:")),
          C(L("OK 1, 2; change 3: shorter, no end card", "OK 1, 2; cambia la 3: más corta, sin tarjeta final")),
          P(L("Only the scenes you name are approved, and only the scenes you mark are changed. Silence approves nothing.",
              "Solo se aprueban las escenas que nombras, y solo se cambian las que marcas. El silencio no aprueba nada."))]
    s += [P(L("As a page in your browser", "Como página en tu navegador"), h2),
          P(L(f"When there is a draft video, Claude can also make a page called {mono('storyboard.html')} and tell you "
              "where it is, or open it for you with a <b>Send to Claude</b> button. Either way it needs no internet connection and "
              "nothing leaves your computer.",
              f"Cuando hay un vídeo de borrador, Claude también puede hacer una página llamada {mono('storyboard.html')} y decirte "
              "dónde está, o abrirla con un botón <b>Enviar a Claude</b>. De las dos formas no necesita conexión a internet y nada "
              "sale de tu ordenador.")),
          *B([L("Your draft plays in a phone-shaped frame, with a strip of numbered scenes you can click.",
                "Tu borrador se reproduce en un marco con forma de móvil, con una tira de escenas numeradas en la que puedes hacer clic."),
              L("Each scene has a picture, the spoken line, what is on screen, and buttons: <b>OK</b>, <b>Change</b> (with a box for what "
                "to change) and <b>Watch</b>.",
                "Cada escena tiene una imagen, la frase hablada, lo que se ve en pantalla y botones: <b>OK</b>, <b>Cambiar</b> (con una "
                "caja para decir qué cambiar) y <b>Ver</b>."),
              L("<b>Show safe zone</b> dims roughly where app buttons, the caption and the search bar sit. It is an approximation: "
                "apps differ.",
                "<b>Mostrar zona segura</b> oscurece aproximadamente dónde quedan los botones de la app, el texto y la barra de búsqueda. "
                "Es una aproximación: las apps son distintas."),
              L("The box at the bottom builds your answer. Press <b>Send to Claude</b> and it arrives by itself. If you opened the file "
                "yourself, or you are on another device, press <b>Copy my answer</b> and paste it into the chat.",
                "La caja de abajo construye tu respuesta. Pulsa <b>Enviar a Claude</b> y llega sola. Si abriste el archivo por tu cuenta, "
                "o estás en otro dispositivo, pulsa <b>Copiar mi respuesta</b> y pégala en el chat.")]),
          P(L("What approval protects", "Qué protege la aprobación"), h2),
          P(L("An approval belongs to the scene <b>as you saw it</b> (its length, its words and its picture). If Claude changes a scene "
              "afterwards, it shows as \"changed since your OK\" and asks again. Moving a scene earlier or later because something "
              "before it was cut does not count as a change. Captions style, loudness and colour tuning do not need a new OK.",
              "Una aprobación pertenece a la escena <b>tal como la viste</b> (su duración, sus palabras y su imagen). Si Claude cambia una "
              "escena después, aparece como \"cambiada desde tu OK\" y vuelve a preguntar. Mover una escena antes o después porque se "
              "cortó algo anterior no cuenta como cambio. El estilo de los subtítulos, el volumen y el ajuste de color no necesitan un "
              "nuevo OK.")),
          P(L("Before the <b>final export</b>, Claude runs a check: if any scene is unapproved or changed, it does not export and "
              "tells you which. Previews and test renders are never held up. If you want to skip it, say <b>\"export anyway\"</b>: "
              "Claude records that and carries on. With no storyboard, nothing is checked and everything works as before.",
              "Antes de la <b>exportación final</b>, Claude hace una comprobación: si alguna escena no está aprobada o ha cambiado, no "
              "exporta y te dice cuál. Las vistas previas y los renders de prueba nunca se retrasan. Si quieres saltártela, di "
              "<b>\"exporta igualmente\"</b>: Claude lo anota y sigue. Sin storyboard no se comprueba nada y todo funciona como antes."))]

    s += [KeepTogether([
              P(L("Notes on a stretch of the video", "Notas sobre un tramo del vídeo"), h2),
              P(L("After a draft (chapter 7), you can mark a stretch by its times and say what to do there. Write one line per note:",
                  "Después de un borrador (capítulo 7), puedes marcar un tramo por sus tiempos y decir qué hacer ahí. Escribe una línea por nota:")),
              C(L("0:12-0:18 change: caption smaller\n0:30-0:36 keep\n0:41 question: why the whoosh?\nscene 3 cut",
                  "0:12-0:18 cambia: subtítulo más pequeño\n0:30-0:36 deja\n0:41 pregunta: ¿por qué el whoosh?\nescena 3 corta"))]),
          P(L("<b>Times</b> can be written <b>0:12-0:18</b> or <b>0:12 to 0:18</b>. A single time, like <b>0:41</b>, means that second. "
              "With a storyboard, <b>scene 3</b> means that scene's times.",
              "<b>Los tiempos</b> se escriben <b>0:12-0:18</b> o <b>0:12 a 0:18</b>. Un tiempo solo, como <b>0:41</b>, es ese segundo. "
              "Con storyboard, <b>escena 3</b> son los tiempos de esa escena.")),
          P(L("<b>The kind</b> can be written in English (<b>change</b>, <b>cut</b>, <b>keep</b>, <b>question</b>) or in Spanish "
              "(<b>cambia</b>, <b>corta</b>, <b>deja</b>, <b>pregunta</b>).",
              "<b>El tipo</b> se puede escribir en inglés (<b>change</b>, <b>cut</b>, <b>keep</b>, <b>question</b>) o en español "
              "(<b>cambia</b>, <b>corta</b>, <b>deja</b>, <b>pregunta</b>).")),
          *B([L("<b>change</b> and <b>cut</b> are done only in that stretch. <b>keep</b> is a promise: nothing in it changes. "
                "<b>question</b> gets an answer, not an edit.",
                "<b>cambia</b> y <b>corta</b> se hacen solo en ese tramo. <b>deja</b> es una promesa: nada de ahí cambia. "
                "<b>pregunta</b> recibe una respuesta, no una edición."),
              L("If a change overlaps a keep, Claude does not guess: it asks you which one wins.",
                "Si un cambio se solapa con un tramo que quieres mantener, Claude no adivina: te pregunta cuál manda."),
              L("After editing, Claude checks that it touched nothing outside your notes, shows you a preview of each changed "
                "stretch, and closes each note with one line saying exactly what changed.",
                "Después de editar, Claude comprueba que no tocó nada fuera de tus notas, te enseña una vista previa de cada tramo "
                "cambiado y cierra cada nota con una línea que dice exactamente qué cambió."),
              L("A note is <b>closed</b> once Claude has made the change or answered the question. Closed notes leave the list of "
                "open ones and keep the reply Claude wrote. When a cut removes seconds, the later notes, open or closed, move "
                "with the video, so each one still points at the same moment.",
                "Una nota está <b>cerrada</b> cuando Claude ha hecho el cambio o ha respondido la pregunta. Las cerradas salen de la "
                "lista de abiertas y conservan la respuesta que Claude escribió. Cuando un corte quita segundos, las notas "
                "posteriores, abiertas o cerradas, se mueven con el vídeo, para que cada una siga apuntando al mismo momento.")]),
          C(L("Claude asks: 0:07-0:12 (cut) overlaps 0:06-0:09 (keep). Which one wins?",
              "Claude pregunta: 0:07-0:12 (corta) se solapa con 0:06-0:09 (deja). ¿Cuál manda?"))]

    # ------------------------------------------------------------------ 6
    s += [CondPageBreak(100 * mm), P(L("6. Editing like another video", "6. Editar como otro vídeo"), h1),
          P(L("Give Claude a video or reel and say \"edit it like this\". A reference sets how fast the video moves as well as how it "
              "looks, so Claude measures it instead of judging by eye.",
              "Dale a Claude un vídeo o un reel y di \"edítalo como este\". Una referencia marca lo rápido que se mueve el vídeo además "
              "de cómo se ve, así que Claude lo mide en lugar de juzgarlo a ojo.")),
          *B([L("<b>It studies the look</b>: the colours, the type, how captions highlight words, the layouts, what graphics appear, "
                "how it opens and ends. It writes that down and tells you which of your saved looks fits and what differs.",
                "<b>Estudia el aspecto</b>: los colores, la tipografía, cómo resaltan las palabras los subtítulos, las composiciones, "
                "qué gráficos aparecen, cómo empieza y cómo acaba. Lo anota y te dice cuál de tus estilos guardados encaja y en qué "
                "se diferencia."),
              L("<b>It measures the pace</b>: how often the picture changes each second, the longest stretch where nothing changes, "
                "words per second, and when the first word comes.",
                "<b>Mide el ritmo</b>: cada cuánto cambia la imagen por segundo, el tramo más largo sin ningún cambio, palabras por "
                "segundo y cuándo llega la primera palabra."),
              L("<b>After the edit it measures yours</b> and compares. If your edit is within about 20% on every number it says so. "
                "If not, it lists what differs and what to try: more changes on stressed words, something on screen in the longest still "
                "stretch.",
                "<b>Después de editar mide el tuyo</b> y compara. Si tu edición está dentro de un 20 % aproximadamente en cada cifra, "
                "lo dice. Si no, enumera en qué se diferencia y qué probar: más cambios en las palabras acentuadas, algo en pantalla en "
                "el tramo más largo sin cambios.")]),
          P(L("What it borrows, and what it never does", "Qué toma prestado y qué no hace nunca"), h2),
          P(L("It borrows <b>format, type and pacing only</b>. It never reuses another creator's lines, titles, music or footage. "
              "Downloaded references are for private study only, kept in the project folder, and Claude offers to delete them when "
              "the edit is done. Only use references you may study.",
              "Toma prestados <b>solo el formato, la tipografía y el ritmo</b>. No reutiliza nunca las frases, los títulos, la música ni "
              "las imágenes de otro creador. Las referencias descargadas son solo para estudio privado, se guardan en la carpeta del "
              "proyecto y Claude se ofrece a borrarlas cuando termina la edición. Usa solo referencias que puedas estudiar.")),
          note(L("Good to know", "Conviene saber"), [
              L("The numbers describe pace, not quality: a calm video is not wrong. If you want yours calmer on purpose, say so and "
                "Claude moves on. Compare like with like: a talking head against a montage is not a fair comparison.",
                "Las cifras describen el ritmo, no la calidad: un vídeo tranquilo no está mal. Si quieres el tuyo más tranquilo a "
                "propósito, dilo y Claude sigue. Compara cosas parecidas: un vídeo hablando a cámara frente a un montaje no es una "
                "comparación justa.")]),
          P(L("Brand sheets", "Fichas de marca"), h2),
          P(L("The first time you edit for a brand, Claude can offer a <b>brand sheet</b>: one page showing your fonts, colours and caption "
              "styles, handy to share with anyone who makes graphics for you. You can base it on an account you like (it studies its "
              "last few videos), a Canva brand kit, your website, or only what is already saved. It opens offline and is updated whenever "
              "a brand setting changes.",
              "La primera vez que editas para una marca, Claude puede ofrecerte una <b>ficha de marca</b>: una página que muestra tus "
              "fuentes, colores y estilos de subtítulos, útil para compartir con quien te haga gráficos. Puedes basarla en una cuenta que "
              "te guste (estudia sus últimos vídeos), un kit de marca de Canva, tu web, o solo lo que ya está guardado. Se abre sin "
              "conexión y se actualiza cada vez que cambia un ajuste de la marca."))]

    # ------------------------------------------------------------------ 7
    s += [CondPageBreak(90 * mm), P(L("7. Quicker changes", "7. Cambios más rápidos"), h1),
          P(L("Rendering video is slow, and a small change used to mean redoing a lot. Three things make changes quicker.",
              "Renderizar vídeo es lento, y un cambio pequeño solía significar rehacer mucho. Tres cosas hacen los cambios más rápidos."))]
    s += [P(L("Only what changed is redone", "Solo se rehace lo que cambió"), h2),
          P(L("Claude keeps a record of each slow step that is finished (the retouch, each graphic, the letters behind you) and what "
              "each one was made from. When you change something, it redoes only the steps that read it. Change a title's text and the "
              "title and the final video are redone, but the retouch is not. If anything it depends on changed, it says why.",
              "Claude lleva un registro de cada paso lento que ya está terminado (el retoque, cada gráfico, las letras detrás de ti) y "
              "de qué se hizo cada uno. Cuando cambias algo, rehace solo los pasos que lo usan. Cambia el texto de un título y se "
              "rehacen el título y el vídeo final, pero no el retoque. Si algo de lo que depende cambió, dice por qué.")),
          P(L("A quick preview of one stretch", "Una vista previa rápida de un tramo"), h2),
          P(L("To judge a change without waiting for the whole video, Claude makes a <b>half-size preview of just that stretch</b>, "
              "with half a second either side, with the graphics, captions and sound in place. It is for timing, position and sound. "
              "It is <b>not the finished video</b>: the real export is always made in full and checked.",
              "Para juzgar un cambio sin esperar al vídeo entero, Claude hace una <b>vista previa a mitad de tamaño solo de ese "
              "tramo</b>, con medio segundo de margen a cada lado, con los gráficos, los subtítulos y el sonido en su sitio. Sirve "
              "para el momento, la posición y el sonido. <b>No es el vídeo terminado</b>: la exportación real se hace siempre completa "
              "y se comprueba.")),
          P(L("The slowest step comes last", "Lo más lento va al final"), h2),
          P(L("Retouch and background blur are the slowest part, and they are tied to the exact picture they were made on: change a cut "
              "or the colour afterwards and they must be rebuilt. So Claude settles the cut, the sound, the fillers and the graphics "
              "first, shows you a draft <b>without</b> retouch, and builds the retouch only once you have approved. Graphics, captions "
              "and sound can still change afterwards without redoing it.",
              "El retoque y el desenfoque de fondo son lo más lento, y están ligados a la imagen exacta sobre la que se hicieron: si "
              "cambias un corte o el color después, hay que rehacerlos. Por eso Claude cierra primero el corte, el sonido, las "
              "muletillas y los gráficos, te enseña un borrador <b>sin</b> retoque y construye el retoque solo cuando has aprobado. "
              "Los gráficos, los subtítulos y el sonido todavía pueden cambiar después sin rehacerlo.")),
          note(L("One exception", "Una excepción"), [
              L("If anyone but you is recognisable in the footage (bystanders, customers, children), the faces are pixelated "
                "<b>before</b> any draft is shown, so no preview ever shows them. In that case the retouch comes first, as it used to. "
                "Pixelating hides faces only: voices, name tags and licence plates stay, and a small, side-on or turned-away face can be missed.",
                "Si en el material se reconoce a alguien que no seas tú (transeúntes, clientes, niños), sus caras se pixelan <b>antes</b> "
                "de enseñar ningún borrador, para que ninguna vista previa las muestre. En ese caso el retoque va primero, como antes. "
                "Pixelar oculta solo las caras: las voces, los identificadores con nombre y las matrículas se quedan, y una cara "
                "pequeña, de perfil o vuelta puede escaparse.")]),
          P(L("Faster on a better computer", "Más rápido en un ordenador mejor"), h2),
          P(L("A faster processor shortens the slow steps: transcription, the main renders, retouch masks and animated graphics. "
              "Retouch masks can also be built on several processor cores at once, which was about twice as fast on four cores in a "
              "test. The result is very close to the single-core one but not identical where the face tracker loses the face for a moment. "
              "Claude can check this on your own footage first (a built-in comparison) and falls back to the single-core method if the "
              "two differ. Since version 2.26.0 the masks are worked out only in the box around the face, so they come out the "
              "same to the pixel and sooner: about a quarter less time on a vertical close-up, and about three times faster on a "
              "wide shot where the face is small. With an NVIDIA graphics card, transcription and the in-between renders "
              "run on it: in a test on an RTX 5060 Ti, 2 minutes of speech took 6 seconds instead of 26, with the same "
              "words. Your computer's power matters: on a laptop, plug it in, because battery mode can slow long jobs.",
              "Un procesador más rápido acorta los pasos lentos: la transcripción, los renders principales, las máscaras de retoque y "
              "los gráficos animados. Las máscaras de retoque también pueden construirse en varios núcleos del procesador a la vez, lo "
              "que en una prueba fue casi el doble de rápido con cuatro núcleos. El resultado es muy parecido al de un solo núcleo, "
              "pero no idéntico donde el seguimiento de la cara la pierde un momento. Claude puede comprobarlo antes con tu propio "
              "material (una comparación incorporada) y vuelve al método de un solo núcleo si no coinciden. Desde la versión 2.26.0 "
              "las máscaras se calculan solo en el recuadro alrededor de la cara, así que salen idénticas al píxel y antes: "
              "alrededor de una cuarta parte menos de tiempo en un primer plano vertical, y unas tres veces más rápido en un plano "
              "abierto donde la cara es pequeña. Con una tarjeta gráfica NVIDIA, la transcripción y los renders intermedios "
              "se hacen en ella: en una prueba con una RTX 5060 Ti, 2 minutos de voz tardaron 6 segundos en vez de 26, con "
              "las mismas palabras. La energía del ordenador "
              "importa: en un portátil, conéctalo a la corriente, porque el modo batería puede ralentizar los trabajos largos."))]

    # ------------------------------------------------------------------ 8
    s += [CondPageBreak(70 * mm), P(L("8. Several videos at once", "8. Varios vídeos a la vez"), h1),
          P(L("At the start of the first edit in a session, Claude asks once whether this is the only video or whether more are "
              "waiting. If you have several, it can edit them together.",
              "Al empezar la primera edición de una sesión, Claude pregunta una vez si es el único vídeo o si hay más esperando. Si "
              "tienes varios, puede editarlos juntos.")),
          *B([L("You answer the questions <b>once</b>, for all of them: brand, platform, openings and endings, extras, fillers.",
                "Respondes a las preguntas <b>una sola vez</b>, para todos: marca, plataforma, aperturas y finales, extras, muletillas."),
              L("Each video gets its own folder and runs the normal edit, <b>two at a time</b> so the computer is not overloaded.",
                "Cada vídeo tiene su propia carpeta y sigue la edición normal, <b>de dos en dos</b> para no sobrecargar el ordenador."),
              L("You then see <b>every cut plan and draft in one list</b> and approve or change each one.",
                "Después ves <b>todos los planes de corte y borradores en una sola lista</b> y apruebas o cambias cada uno."),
              L("Only after your approval does Claude make the final exports, two at a time.",
                "Solo después de tu aprobación hace Claude las exportaciones finales, de dos en dos."),
              L("If one video fails, the others carry on, and Claude tells you which and why.",
                "Si un vídeo falla, los demás siguen, y Claude te dice cuál y por qué.")]),
          P(L("Editing one video at a time works exactly as before. Say \"it's only this one\" and Claude does not ask again in that "
              "session.",
              "Editar un vídeo cada vez funciona exactamente como antes. Di \"es solo este\" y Claude no vuelve a preguntar en esa "
              "sesión."))]

    # ------------------------------------------------------------------ 9
    s += [CondPageBreak(110 * mm), P(L("9. Your settings, brands and corrections", "9. Tus ajustes, marcas y correcciones"), h1),
          P(L(f"Everything the skill remembers about you is in {mono('~/.video-editor/')}, outside the skill, so "
              "updates never touch it.",
              f"Todo lo que la skill recuerda sobre ti está en {mono('~/.video-editor/')}, fuera de la skill, así que las "
              "actualizaciones nunca lo tocan.")),
          ]
    s += grid([[L("File or place", "Archivo o lugar"), L("What it holds", "Qué contiene")],
               ["my-setup.md",
                L("Your computer, encoders, tools, cameras, folders, languages, and one section per brand: colours, fonts, "
                  "caption look, logos, end card, usual platforms, usual call to action, zooms, look defaults. You can edit it by hand, or "
                  "just ask Claude to change something.",
                  "Tu ordenador, codificadores, herramientas, cámaras, carpetas, idiomas, y una sección por marca: colores, fuentes, "
                  "aspecto de los subtítulos, logos, tarjeta final, plataformas habituales, llamada a la acción habitual, zooms y "
                  "valores de aspecto. Puedes editarlo a mano, o simplemente pedirle a Claude que cambie algo.")],
               ["word-fixes.json",
                L("Words a transcriber always gets wrong (brand names, products, foreign words), applied to every video",
                  "Palabras que un transcriptor siempre se equivoca (nombres de marca, productos, palabras extranjeras), aplicadas a todos los vídeos")],
               ["skill-issues.md",
                L("Problems Claude logged so the skill can be fixed (chapter 11)",
                  "Problemas que Claude anotó para poder arreglar la skill (capítulo 11)")],
               [L("retouch.json (in a video's folder)", "retouch.json (en la carpeta de un vídeo)"),
                L("Retouch levels for that one video only", "Niveles de retoque solo para ese vídeo")],
               [L("project.md (in a video's folder)", "project.md (en la carpeta de un vídeo)"),
                L("What is done for that video, your choices and approvals, so you can continue later",
                  "Lo que está hecho de ese vídeo, tus decisiones y aprobaciones, para poder seguir más tarde")]],
              [48, 122])
    s += [P(L("Changing how videos are edited", "Cambiar cómo se editan tus vídeos"), h2),
          P(L("Just ask: \"less blur\", \"too slow\", \"always put the logo here\". Claude makes the change and writes a dated one-line note "
              "in your settings, so it never asks again. It records what you said, not a guess at why.",
              "Simplemente pídelo: \"menos desenfoque\", \"va muy lento\", \"pon siempre el logo aquí\". Claude hace el cambio y escribe "
              "una nota con fecha de una línea en tus ajustes, para no volver a preguntar. Anota lo que dijiste, no una suposición de "
              "por qué.")),
          P(L("Correcting a word", "Corregir una palabra"), h2),
          P(L("If a word is spelled wrong in the captions (a brand, a product, a foreign word), say so. Claude fixes it for this video "
              "and asks once whether to remember it for every video. If yes, it is saved and applied from then on.",
              "Si una palabra sale mal escrita en los subtítulos (una marca, un producto, una palabra extranjera), dilo. Claude la "
              "corrige en este vídeo y pregunta una vez si quieres recordarla para todos. Si dices que sí, se guarda y se aplica a "
              "partir de entonces.")),
          P(L("Defaults for a brand", "Valores por defecto de una marca"), h2),
          P(L("After the first transcript for a brand, Claude asks once about straight cuts or small punch-in zooms, and whether colour "
              "boost, skin softening, beautify, teeth whitening and background blur should be applied to every video, or only when "
              "you ask. It shows before-and-after frames from your own footage. Defaults you set to \"every video\" are applied "
              "without asking again.",
              "Tras la primera transcripción de una marca, Claude pregunta una vez por los cortes secos o los pequeños zooms, y si el "
              "realce de color, el suavizado de piel, el embellecido, el blanqueado de dientes y el desenfoque de fondo deben "
              "aplicarse a todos los vídeos o solo cuando lo pidas. Te enseña fotogramas de antes y después de tu propio material. "
              "Los valores que marcas como \"todos los vídeos\" se aplican sin volver a preguntar.")),
          note(L("Skin softening and skin tones", "Suavizado de piel y tonos de piel"), [
              L("The skin mask was tuned on light-to-medium skin. On the first retouch for each person, Claude checks the mask on a "
                "frame and adjusts it. If skin looks wrong, say the time and Claude fixes the video and logs it.",
                "La máscara de piel se ajustó con pieles de tono claro a medio. En el primer retoque de cada persona, Claude comprueba "
                "la máscara en un fotograma y la ajusta. Si la piel se ve mal, di el minuto y Claude arregla el vídeo y lo anota.")])]

    # ------------------------------------------------------------------ 10
    s += [CondPageBreak(130 * mm), P(L("10. What gets checked for you", "10. Qué se comprueba por ti"), h1),
          P(L("Claude checks these on every edit, and fixes what it finds before telling you the video is done.",
              "Claude comprueba esto en cada edición y arregla lo que encuentra antes de decirte que el vídeo está terminado."))]
    s += grid([[L("Check", "Comprobación"), L("What it catches", "Qué detecta")],
               [L("Every cut, before rendering", "Cada corte, antes de renderizar"),
                L("A word clipped in half, a scrap of a removed word, a cut that flashes by",
                  "Una palabra cortada a la mitad, un resto de una palabra quitada, un corte que pasa como un destello")],
               [L("The export", "La exportación"),
                L("Black frames, a stray single frame left by a cut, picture and sound that end at different times, sound "
                  "that cuts out, missing colour tags (faces look darker and redder without them), words clipped at a cut",
                  "Fotogramas negros, un fotograma suelto que dejó un corte, imagen y sonido que terminan en momentos distintos, sonido "
                  "que se corta, etiquetas de color que faltan (sin ellas las caras se ven más oscuras y rojizas), palabras recortadas en un corte")],
               [L("The opening", "El arranque"),
                L("A black first frame, a clipped first word, silence before you speak, a sound effect on your first "
                  "word, nothing to read with the sound off. It also shows you the words of the first 3 seconds and asks: is that the "
                  "promise or the question, not a greeting?",
                  "Un primer fotograma negro, una primera palabra recortada, silencio antes de hablar, un efecto de sonido sobre tu primera "
                  "palabra, nada que leer con el sonido apagado. También te enseña las palabras de los primeros 3 segundos y pregunta: "
                  "¿es eso la promesa o la pregunta, y no un saludo?")],
               [L("App buttons", "Botones de las apps"),
                L("On vertical video, captions, titles or tags hidden under TikTok, Reels or Shorts buttons",
                  "En vídeo vertical, subtítulos, títulos o etiquetas tapados por los botones de TikTok, Reels o Shorts")],
               [L("Captions", "Subtítulos"),
                L("Two or more words flashing by in under 0.8 s, captions faster than about 21 letters a second, captions that "
                  "would wrap to more than two lines",
                  "Dos o más palabras que pasan en menos de 0,8 s, subtítulos más rápidos que unas 21 letras por segundo, subtítulos "
                  "que ocuparían más de dos líneas")],
               [L("Graphics on your face", "Gráficos sobre tu cara"),
                L("A title, tag, emoji or pop-in that covers 4% or more of your face at any moment it is on screen: Claude measures it "
                  "on the real picture and says which way to move it",
                  "Un título, etiqueta, emoji o producto que cubre el 4 % o más de tu cara en algún momento mientras está en pantalla: "
                  "Claude lo mide sobre la imagen real y dice hacia dónde moverlo")],
               [L("Faces and zooms", "Caras y zooms"),
                L("A zoom that would cut off the top of your head: that shot stays unzoomed",
                  "Un zoom que cortaría la parte de arriba de tu cabeza: ese plano se queda sin zoom")],
               [L("The edit in numbers", "La edición en cifras"),
                L("Length before and after, pieces kept, retakes and fillers removed, pauses left, loudness and "
                  "true peak, picture size and frame rate",
                  "Duración antes y después, tramos conservados, repeticiones y muletillas quitadas, pausas que quedan, volumen y "
                  "pico real, tamaño de imagen y velocidad de fotogramas")]], [40, 130])
    s += [P(L("The fix loop", "El ciclo de arreglos"), h2),
          P(L("The export and opening checks run together and name what to fix for each finding, such as \"a cut left one stray "
              "frame\" or \"the first word starts too soon\". Claude fixes it, exports again and checks again. If the same failure comes "
              "back <b>three times</b>, it stops and tells you what fails and what it tried, instead of looping. Warnings (not failures) "
              "are told to you in one line.",
              "Las comprobaciones de la exportación y del arranque se hacen juntas e indican qué arreglar en cada hallazgo, por ejemplo "
              "\"un corte dejó un fotograma suelto\" o \"la primera palabra empieza demasiado pronto\". Claude lo arregla, vuelve a "
              "exportar y a comprobar. Si el mismo fallo vuelve <b>tres veces</b>, se detiene y te cuenta qué falla y qué probó, en lugar "
              "de dar vueltas. Los avisos (que no son fallos) te los cuenta en una línea."))]

    # ------------------------------------------------------------------ 11
    s += [CondPageBreak(100 * mm), P(L("11. Updates, problems and privacy", "11. Actualizaciones, problemas y privacidad"), h1),
          P(L("Updating", "Actualizar"), h2),
          P(L(f"Updates arrive through Claude Code's plugin system. Type {mono('/plugin')}, open <b>Marketplaces</b>, "
              "choose <b>malenaaza</b> and update, or turn on <b>auto-update</b> there once. Then start a new session. If you allow it "
              "(it asks once), Claude also checks once a week and tells you in one line when a newer version exists. That check only "
              "contacts GitHub and sends nothing about you. To see your version, ask \"which version of the skill do I have?\".",
              f"Las actualizaciones llegan por el sistema de plugins de Claude Code. Escribe {mono('/plugin')}, abre <b>Marketplaces</b>, "
              "elige <b>malenaaza</b> y actualiza, o activa ahí la <b>actualización automática</b> una vez. Después empieza una sesión "
              "nueva. Si lo permites (lo pregunta una vez), Claude también comprueba una vez por semana y te avisa en una línea cuando "
              "hay una versión más nueva. Esa comprobación solo contacta con GitHub y no envía nada sobre ti. Para ver tu versión, "
              "pregunta \"¿qué versión de la skill tengo?\".")),
          P(L("Please do not edit the skill's own files. Preferences go in your settings: ask Claude and it saves them there.",
              "Por favor, no edites los archivos de la propia skill. Las preferencias van en tus ajustes: pídeselo a Claude y las "
              "guarda ahí.")),
          P(L("When something looks or sounds wrong", "Cuando algo se ve o se oye mal"), h2),
          P(L(f"Say what and when: <i>\"the skin looks bad at 3:32\"</i>, <i>\"a word got cut\"</i>. Claude keeps fixing the video in front "
              "of you, and also logs the problem: it saves the frame (or a few seconds of audio) in the project folder, writes an entry in "
              f"{mono('skill-issues.md')}, and tells you in one line. Those frames show your face and voice, so they stay "
              "on your computer.",
              "Di qué y cuándo: <i>\"la piel se ve mal en el 3:32\"</i>, <i>\"se cortó una palabra\"</i>. Claude sigue arreglando el "
              "vídeo que tienes delante y además anota el problema: guarda el fotograma (o unos segundos de audio) en la carpeta del "
              f"proyecto, escribe una entrada en {mono('skill-issues.md')} y te lo dice en una línea. Esos fotogramas muestran tu cara y "
              "tu voz, así que se quedan en tu ordenador.")),
          P(L("Reporting to the author", "Avisar a quien creó la skill"), h2),
          P(L("Claude offers once: \"Do you want to send this to the skill's author, so it gets fixed for everyone?\" If you say yes, it "
              "writes the report on your computer, removes your home folder path and user name, <b>shows it to you</b>, and gives you a link "
              "to a pre-filled GitHub issue (or an email). <b>Nothing is sent unless you send it yourself.</b> Frames, audio and video are "
              "never included, and GitHub issues are public. You can suggest ideas the same way.",
              "Claude te lo ofrece una vez: \"¿Quieres enviar esto a quien creó la skill, para que se arregle para todos?\" Si dices "
              "que sí, escribe el informe en tu ordenador, quita la ruta de tu carpeta personal y tu nombre de usuario, <b>te lo "
              "enseña</b> y te da un enlace a una incidencia de GitHub ya rellenada (o un correo). <b>No se envía nada si no lo envías "
              "tú.</b> Nunca se incluyen fotogramas, audio ni vídeo, y las incidencias de GitHub son públicas. Las ideas se pueden "
              "proponer de la misma manera.")),
          P(L("Privacy at a glance", "La privacidad de un vistazo"), h2),
          *B([L("Your videos, audio, transcripts, frames, masks and exports never leave your computer.",
                "Tus vídeos, el audio, las transcripciones, los fotogramas, las máscaras y las exportaciones nunca salen de tu ordenador."),
              L("The internet is used to install tools (with your OK), to download model files once, to check for updates (only if you "
                "said yes), to download a video when you give a link, and by Claude when it searches the web for hashtags.",
                "Internet se usa para instalar herramientas (con tu permiso), para descargar los archivos de modelos una vez, para "
                "buscar actualizaciones (solo si dijiste que sí), para descargar un vídeo cuando das un enlace, y lo usa Claude cuando "
                "busca hashtags en la web."),
              L(f"The full statement is in {mono('PRIVACY.md')} in the repository.",
                f"La declaración completa está en {mono('PRIVACY.md')} en el repositorio.")])]

    # ------------------------------------------------------------------ 12
    s += [CondPageBreak(150 * mm), P(L("12. If something goes wrong", "12. Si algo sale mal"), h1)]
    s += grid([[L("What you see", "Qué ves"), L("What to do", "Qué hacer")],
               [L("Claude does not seem to know the skill", "Claude no parece conocer la skill"),
                L("Restart Claude Code after installing. Type /plugin to check that video-editor is "
                  "installed. If you also have an old copy in ~/.claude/skills/, say \"update my video-editor skill\" so it is "
                  "removed and Claude does not find it twice.",
                  "Reinicia Claude Code después de instalar. Escribe /plugin para comprobar que video-editor está instalado. Si además "
                  "tienes una copia antigua en ~/.claude/skills/, di \"actualiza mi skill video-editor\" para que se elimine y Claude no "
                  "la encuentre dos veces.")],
               [L("It asks to install something", "Te pide instalar algo"),
                L("That is normal on first use. Say yes to what you are comfortable with; it explains "
                  "what each tool is for.",
                  "Es normal la primera vez. Di que sí a lo que te parezca bien; te explica para qué sirve cada herramienta.")],
               [L("It is slow on a laptop", "Va lento en un portátil"),
                L("Plug it in. On battery, long jobs (transcription, retouch, export) can take much longer.",
                  "Conéctalo a la corriente. Con batería, los trabajos largos (transcripción, retoque, exportación) pueden tardar mucho más.")],
               [L("Big files fail or time out", "Los archivos grandes fallan o dan error por tiempo"),
                L("Check that your work folder is not inside OneDrive, iCloud, Dropbox or Google Drive, and "
                  "that there is free disk space. Ask Claude to check the folder.",
                  "Comprueba que tu carpeta de trabajo no esté dentro de OneDrive, iCloud, Dropbox o Google Drive, y que haya espacio "
                  "libre en el disco. Pídele a Claude que revise la carpeta.")],
               [L("Claude can't see my folders", "Claude no ve mis carpetas"),
                L("You may be on a temporary computer in the cloud (from the web or the phone). Open Claude Code on your own "
                  "computer and ask there, or attach your files and download the finished video.",
                  "Puede que estés en un ordenador temporal de internet (desde la web o el móvil). Abre Claude Code en tu "
                  "ordenador y pídeselo allí, o adjunta tus archivos y descarga el vídeo terminado.")],
               [L("The footage looks grey and flat", "El material se ve gris y plano"),
                L("It may be Log. Tell Claude your camera; you download the camera maker's official LUT.",
                  "Puede ser Log. Dile a Claude tu cámara; tú descargas la LUT oficial del fabricante.")],
               [L("A brand name is spelled wrong in captions", "Un nombre de marca sale mal escrito en los subtítulos"),
                L("Tell Claude the right spelling and say yes when it offers to remember it.",
                  "Dile a Claude la grafía correcta y di que sí cuando te ofrezca recordarla.")],
               [L("Skin, blur or a word looks wrong at a time in the video", "La piel, el desenfoque o una palabra fallan en un momento del vídeo"),
                L("Tell Claude the time and what you see (chapter 11). It fixes it and logs it.",
                  "Dile a Claude el minuto y lo que ves (capítulo 11). Lo arregla y lo anota.")],
               [L("Faces of other people are visible", "Se ven las caras de otras personas"),
                L("Tell Claude before the draft that others appear: it pixelates them first. It cannot "
                  "hide voices, name tags or licence plates.",
                  "Dile a Claude antes del borrador que aparecen otras personas: las pixela primero. No puede ocultar voces, "
                  "identificadores con nombre ni matrículas.")],
               [L("The export check keeps failing", "La comprobación de la exportación sigue fallando"),
                L("After three tries Claude stops and tells you why. Share that with it; you can also "
                  "report it (chapter 11).",
                  "Tras tres intentos Claude se detiene y te dice por qué. Cuéntaselo a Claude; también puedes avisar a quien creó la skill (capítulo 11).")],
               [L("Claude changed something you had approved", "Claude cambió algo que habías aprobado"),
                L("It should show the scene as \"changed since your OK\" and ask again. If it "
                  "did not, say so: that is worth reporting.",
                  "Debería mostrar la escena como \"cambiada desde tu OK\" y volver a preguntar. Si no lo hizo, díselo: merece la "
                  "pena avisar.")]], [55, 115])
    s += [P(L("A note on what is tested", "Una nota sobre lo que está probado"), h2),
          P(L("The skill was developed and used on Windows 11 with an Intel laptop, on Spanish and English videos. Settings for NVIDIA, AMD "
              "and Apple encoders, CUDA transcription, and macOS and Linux commands are included but have not been tested on real "
              "hardware. Every encoder is test-encoded before use, so a setting that does not work on your machine is never picked.",
              "La skill se desarrolló y se usó en Windows 11 con un portátil Intel, con vídeos en español y en inglés. Los ajustes para "
              "codificadores NVIDIA, AMD y Apple, la transcripción con CUDA y los comandos de macOS y Linux están incluidos, pero no se "
              "han probado en equipos reales. Cada codificador se prueba antes de usarse, así que nunca se elige un ajuste que no "
              "funcione en tu equipo."))]

    # ------------------------------------------------------------------ 13 (videos you don't film)
    s += [CondPageBreak(150 * mm), P(L("13. Videos you don't film", "13. Vídeos que no grabas"), h1),
          P(L("Not every video needs you in front of a camera. Claude can make them from a script, and you approve the script "
              "before anything is recorded. This is the photo-reels skill.",
              "No todos los vídeos necesitan que te pongas delante de la cámara. Claude puede hacerlos a partir de un guion, y "
              "tú apruebas el guion antes de grabar nada. Es la skill photo-reels.")),
          P(L("A. You as a cut-out sticker presenter", "A. Tú como presentadora recortada, tipo pegatina"), h2),
          P(L("This is the paper-scrapbook look: your face cut out with a white outline, moving between colourful backgrounds, with a "
              "sticker or card for each idea (an emoji, a label, a checklist that ticks as you say each item, a chat window that types). "
              "You appear, but you never film.",
              "Es el aspecto de álbum de recortes: tu cara recortada con un borde blanco, que se mueve entre fondos de colores, con una "
              "pegatina o una tarjeta para cada idea (un emoji, una etiqueta, una lista que se marca según dices cada punto, una ventana "
              "de chat que escribe). Sales tú, pero no grabas nada.")),
          *B([L("<b>Your pictures:</b> 8 to 10 head-and-shoulders pictures of you with different expressions (talking, surprised, worried, "
                "smiling, pointing), against a plain light background. If you only have a few photos, Claude gives you a short prompt to make "
                "the other expressions in an image generator such as Google Flow, using your photos as the reference. Keep only the ones that "
                "clearly look like you. If the generator returns one sheet with six faces, Claude splits it into separate pictures.",
                "<b>Tus imágenes:</b> de 8 a 10 imágenes tuyas de cabeza y hombros con distintas expresiones (hablando, sorprendida, "
                "preocupada, sonriendo, señalando), sobre un fondo claro liso. Si solo tienes unas pocas fotos, Claude te da un prompt corto "
                "para crear las otras expresiones en un generador de imágenes como Google Flow, con tus fotos como referencia. Quédate solo "
                "con las que se parezcan claramente a ti. Si el generador devuelve una hoja con seis caras, Claude la separa en imágenes sueltas."),
              L("<b>Cutting out:</b> Claude asks before installing the cut-out tool (a download of about 180 MB). It runs on your computer and "
                "your pictures are never uploaded. It cleans the hair edge and shows you the result before going on.",
                "<b>Recortar:</b> Claude te pregunta antes de instalar la herramienta de recorte (una descarga de unos 180 MB). Funciona en tu "
                "ordenador y tus imágenes no se suben a ningún sitio. Limpia el borde del pelo y te enseña el resultado antes de seguir."),
              L("<b>The draft:</b> it is shown to you in the chat, or as a storyboard page if you ask. Then you give your notes: a line that "
                "sounds strange, the ending, a missing sound. Say <b>\"that's all\"</b> when you have finished and Claude remakes it once.",
                "<b>El borrador:</b> te lo enseña en el chat, o como página de storyboard si lo pides. Luego das tus notas: una línea que suena "
                "rara, el final, un sonido que falta. Di <b>\"eso es todo\"</b> cuando termines y Claude lo rehace una sola vez."),
              L("<b>The cover</b> can be made in the same style, and the caption file comes with the video.",
                "<b>La portada</b> se puede hacer con el mismo estilo, y el archivo con el texto de la publicación viene con el vídeo.")]),
          P(L("B. A Reel from six pictures and your voice", "B. Un Reel con seis imágenes tuyas y tu voz"), h2),
          P(L("A fast Reel of about 20 seconds: a hook in huge letters, your pictures dropping in, a freeze with your name, you flying round a "
              "globe in a small plane, a chat that types and a call to action, in your colours and font. Say <b>\"make a Reel with my 6 "
              "photos and my voice\"</b>. You approve the script, give Claude one audio file with all of it, and see stills before the "
              "final video. If you only have one or two photos, ask Claude for the prompt that makes the six expressions.",
              "Un Reel rápido de unos 20 segundos: un gancho en letras enormes, tus imágenes cayendo una a una, un congelado con tu nombre, "
              "tú dando la vuelta a un globo en avioneta, un chat que se escribe y una llamada a la acción, con tus colores y tu fuente. Di "
              "<b>\"haz un Reel con mis 6 fotos y mi voz\"</b>. Apruebas el guion, le das a Claude un solo audio con todo y ves imágenes de "
              "muestra antes del vídeo final. Si solo tienes una o dos fotos, pídele a Claude el prompt que crea las seis expresiones.")),
          P(L("<b>You as a paper doll.</b> Your real face, big, on a small drawn body that walks in, drives past signs with your points, gives its verdict at a dressing table, fills folders with what you name, gets shut "
              "in a lift, walks a red carpet, cries until it floats, disappears under your comments, jumps over your tips in a video game, "
              "changes clothes in a spin, spends a whole \"get ready with me\" day, from the alarm to bed, or lives everyday scenes: the shower, a video call, a fitting room, the shop, a parcel, a before and after, the coffee, the treadmill, a dinner, the sofa. For accounts about editing there are ten more, such as a timeline that gets shorter, an export stuck at 99 % or a green screen. For beauty there are ten more, such as a routine in order, a podium of favourites or a wheel that picks the makeup, three for New Year's Eve, six in a snowy cabin and fourteen at a beauty shop and in its app, where the doll tries colours on. Say <b>\"make me a paper doll\"</b>: Claude gives you the prompt for the body, you make it in "
              "Google Flow (free) with any of the eleven outfits it suggests, and Claude offers a light skin touch-up, and makeup for the dressier outfits, puts your face on it and shows you before going on.",
              "<b>Tú en muñeca de papel.</b> Tu cara real, grande, sobre un cuerpo pequeño dibujado que entra andando, conduce entre carteles con tus "
              "ideas, da su veredicto en un tocador, llena carpetas con lo que nombras, se queda encerrado en un ascensor, pisa una alfombra roja, llora hasta flotar, desaparece bajo tus comentarios, salta tus "
              "consejos en un videojuego, cambia de ropa girando pasa un día entero de \"arréglate conmigo\", del despertador a la cama, o vive escenas del día a día: la ducha, una videollamada, el probador, la tienda, un paquete, un antes y después, el café, la cinta de correr, una cena, el sofá. Para cuentas de edición hay diez más, como una línea de tiempo que se acorta, una exportación parada en el 99 % o una pantalla verde. Para belleza hay diez más, como el orden de la rutina, un podio de favoritos o una ruleta que elige el maquillaje, tres para Nochevieja, seis en una cabaña con nieve y catorce en una tienda de belleza y su app, donde la muñeca se prueba colores. Di <b>\"hazme en muñeca de papel\"</b>: Claude te da el prompt del "
              "cuerpo, lo creas en Google Flow (gratis) con cualquiera de los once conjuntos que te propone, y Claude te ofrece un retoque suave de la piel, y maquillaje para los conjuntos elegantes, le pone tu cara y te la enseña antes de seguir.")),
          P(L("<b>You in a spy film.</b> Hanging from a helicopter until a hand slips, coming down between lasers, cutting the wire at 00:01, "
              "pulling off a mask, or a burning fuse that explodes into your title. Say <b>\"make me an action scene\"</b>: Claude gives you the "
              "prompt for the action outfit.",
              "<b>Tú en una película de espías.</b> Colgada de un helicóptero hasta que se te resbala una mano, bajando entre láseres, cortando el "
              "cable a 00:01, quitándote una máscara, o una mecha que explota en tu título. Di <b>\"hazme una escena de acción\"</b>: Claude te da "
              "el prompt del traje de acción.")),
          box(L("Good to know", "Conviene saber"), [
              L("Claude cannot listen to the video. It checks the picture, the length and the sound levels, and tells you it has not heard the "
                "voice: please play it once before posting.",
                "Claude no puede escuchar el vídeo. Comprueba la imagen, la duración y los niveles de sonido, y te dice que no ha oído la voz: "
                "reprodúcelo una vez antes de publicar."),
              L("If the voice or the pictures were made with AI, use the platform's AI label when you post.",
                "Si la voz o las imágenes se hicieron con IA, usa la etiqueta de IA de la plataforma al publicar."),
              L("Take the format only from videos you admire (a cut-out presenter, a sticker per idea), never another creator's words, "
                "logo or footage.",
                "Del formato de los vídeos que te gustan toma solo la idea (una presentadora recortada, una pegatina por idea), nunca las "
                "palabras, el logo ni el material de otra persona.")])]

    # ------------------------------------------------------------------ 14
    s += [CondPageBreak(110 * mm), P(L("14. Quick reference", "14. Referencia rápida"), h1),
          P(L("Words to say", "Frases para decir"), h2)]
    s += grid([[L("To", "Para"), L("Say", "Di")],
               [L("Start an edit", "Empezar una edición"), L("edit this video for Reels and TikTok: (file or link)", "edita este vídeo para Reels y TikTok: (archivo o enlace)")],
               [L("See the options", "Ver las opciones"), L("what can you do?", "¿qué puedes hacer?")],
               [L("Make a video without filming", "Hacer un vídeo sin grabar"), L("make a Reel with my 6 photos and my voice; make me a paper doll (chapter 13)", "haz un Reel con mis 6 fotos y mi voz; hazme en muñeca de papel (capítulo 13)")],
               [L("See the plan", "Ver el plan"), L("show me the storyboard", "enséñame el storyboard")],
               [L("Approve and change scenes", "Aprobar y cambiar escenas"), L("OK 1, 2; change 3: shorter", "OK 1, 2; cambia la 3: más corta")],
               [L("Skip the approval check", "Saltar la comprobación de aprobación"), L("export anyway", "exporta igualmente")],
               [L("Copy another video's style", "Copiar el estilo de otro vídeo"), L("edit this like this reel: (link)", "edítalo como este reel: (enlace)")],
               [L("Mark a stretch", "Marcar un tramo"), L("0:12-0:18 change: caption smaller", "0:12-0:18 cambia: subtítulo más pequeño")],
               [L("Look at one stretch", "Ver un tramo"), L("show me a preview of 12 to 18 seconds", "enséñame una vista previa de los segundos 12 a 18")],
               [L("Several videos", "Varios vídeos"), L("I have three videos: edit them together", "tengo tres vídeos: edítalos juntos")],
               [L("Change a habit", "Cambiar una costumbre"), L("less blur / always put my logo here / too slow", "menos desenfoque / pon siempre mi logo aquí / va muy lento")],
               [L("Check your version", "Ver tu versión"), L("which version of the skill do I have?", "¿qué versión de la skill tengo?")],
               [L("Update", "Actualizar"), L("update my video-editor skill", "actualiza mi skill video-editor")],
               [L("Report a problem", "Avisar de un problema"), L("say what looks wrong and when; accept the offer to report it", "di qué se ve mal y cuándo; acepta la oferta de avisar")]],
              [55, 115])
    s += [P(L("Behind the scenes", "Entre bastidores"), h2),
          P(L("You never need to run these. They are the new tools Claude uses in this version, in case you are curious.",
              "Nunca necesitas ejecutarlas. Son las herramientas nuevas que Claude usa en esta versión, por si tienes curiosidad."))]
    s += grid([[L("Tool", "Herramienta"), L("What it does", "Qué hace")],
               ["storyboard.py", L("Keeps the storyboard, your approval scene by scene, the page, and the check before the final export",
                                   "Guarda el storyboard, tu aprobación escena por escena, la página y la comprobación antes de la exportación final")],
               ["pace.py", L("Measures how fast a video moves and compares your edit with a reference",
                             "Mide lo rápido que se mueve un vídeo y compara tu edición con una referencia")],
               ["stage.py", L("Remembers which slow steps are finished and what they were made from",
                              "Recuerda qué pasos lentos están terminados y de qué se hicieron")],
               ["section.py", L("Makes a quick half-size preview of one stretch", "Hace una vista previa rápida a mitad de tamaño de un tramo")],
               ["finalcheck.py", L("Runs the export and opening checks together and counts the fix rounds",
                                   "Hace juntas las comprobaciones de la exportación y del arranque y cuenta las rondas de arreglos")],
               ["retouch/maskpar.py", L("Builds the retouch masks on several cores at once, with a comparison against the single-core way",
                                        "Construye las máscaras de retoque en varios núcleos a la vez, con una comparación con el método de un solo núcleo")],
               ["comfyclip.py", L("Makes a script's AI clips with ComfyUI on your computer (optional)",
                                  "Hace los clips de IA de un guion con ComfyUI en tu ordenador (opcional)")]],
              [52, 118])
    s += [Spacer(1, 6), P(L("Questions, bugs and ideas: github.com/malenaaza/video-editor-skill/issues",
                            "Preguntas, errores e ideas: github.com/malenaaza/video-editor-skill/issues"), small)]
    return s


def build():
    global LANG
    for LANG, out in OUTS.items():
        Manual(out).multiBuild(story())
        print(f"Wrote {out} for version {VERSION}")


if __name__ == "__main__":
    build()
