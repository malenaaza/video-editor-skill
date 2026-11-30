"""Builds docs/video-editor-manual.pdf, the user manual for the video-editor plugin.

  python docs/manual/build_manual.py            (needs reportlab: pip install reportlab)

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
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Frame, KeepTogether, NextPageTemplate, PageBreak, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
VERSION = open(os.path.join(REPO, "plugins", "video-editor", "skills", "video-editor", "VERSION"), encoding="utf-8").read().strip()
OUT = os.path.join(REPO, "docs", "video-editor-manual.pdf")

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
                         title="Video Editor for Creators: User manual", author="malenaaza",
                         subject=f"User manual for version {VERSION}")
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="f")
        self.addPageTemplates([PageTemplate(id="cover", frames=[frame]),
                               PageTemplate(id="page", frames=[frame], onPage=self.footer)])

    def footer(self, canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(MUTE)
        canvas.drawString(20 * mm, 11 * mm, f"Video Editor for Creators · user manual · version {VERSION}")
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
    # ------------------------------------------------------------------ cover
    s += [Spacer(1, 55 * mm), P("Video Editor<br/>for Creators", title),
          P("User manual", ParagraphStyle("t2", parent=subtitle, fontName="Helvetica-Bold", textColor=ACCENT, fontSize=17)),
          Spacer(1, 6 * mm),
          P("Edit talking-head Reels, TikToks, Shorts and YouTube videos on your own computer, with Claude doing the work "
            "and you making every decision.", subtitle),
          Spacer(1, 70 * mm),
          P(f"Version {VERSION} · {datetime.date.today():%B %Y}", small),
          P("github.com/malenaaza/video-editor-skill", small)]
    s += [NextPageTemplate("page"), PageBreak()]

    toc = TableOfContents()
    toc.levelStyles = [toc1]
    s += [P("Contents", h1plain), toc, Spacer(1, 8),
          box("New in version " + VERSION, [
              "A <b>storyboard</b> you approve scene by scene, as a table or a page you open in your browser · editing "
              "<b>like another video</b>, with the pace measured · <b>quicker changes</b>: only what changed is redone, and you can "
              "preview one stretch · the slow <b>retouch step comes last</b> · one <b>export check</b> that names what to fix · "
              "retouch masks built on <b>several cores</b>.",
              "These are the newest parts. They have been tested on sample clips, not yet on many real edits. If one feels awkward, "
              "tell Claude: it logs the problem and offers to report it (chapter 11)."]), PageBreak()]

    # ------------------------------------------------------------------ 1
    s += [P("1. What it is", h1),
          P("Video Editor is a plugin for Claude Code. You give it a recording of yourself talking to the camera and say what the "
            "video is for. It cuts out the retakes, pauses and filler words, adds captions and graphics in your brand's style, "
            "cleans the sound, softens skin if you want that, and gives you a finished video plus a ready-to-post pack "
            "(caption, hashtags and cover)."),
          P("<b>You are the director.</b> Claude makes the cuts and the suggestions; you make the final call. Nothing is exported "
            "until you have seen the plan, and your original file is never touched."),
          P("<b>It all happens on your computer.</b> Your videos, audio, transcripts and exports are processed and saved on your own "
            "machine, in a folder you choose. Nothing is sent to the author, who runs no server. (What you type to Claude goes "
            "through Claude itself, under Anthropic's terms.)"),
          P("What you need", h2)]
    s += B(["<b>Claude Code</b>: the terminal, an IDE extension, or the Code tab in the Claude desktop app. It does not work in a "
            "regular Claude.ai chat, because it needs to reach your files and your installed tools.",
            "A computer with room for video: working files can be large. A laptop works, but plug it in for long jobs.",
            "A little time the first time: Claude checks your computer and installs what is missing, with your OK."])
    s += [P("Who does what", h2)]
    s += grid([["You", "Claude"],
               ["Say what you want, in your own words and your own language", "Answers in your language and asks only what it can't work out"],
               ["Decide: the cut plan, the extras, the storyboard", "Suggests, with the time and the reason for each suggestion"],
               ["Look at the draft and the result", "Cuts, renders, checks, and fixes what the checks find"],
               ["Keep your originals", "Works on a copy, never on the original"]], [85, 85])

    # ------------------------------------------------------------------ 2
    s += [CondPageBreak(95 * mm), P("2. Install it", h1),
          P("In Claude Code, type these two commands one after the other:"),
          C("/plugin marketplace add malenaaza/video-editor-skill"),
          C("/plugin install video-editor@malenaaza"),
          P("Then <b>restart Claude Code</b>. If you also want puppet videos (animated characters that say a script, with no one on "
            "camera), install the second plugin too:"),
          C("/plugin install puppet-video@malenaaza"),
          P("The first time you ask for an edit, Claude runs a short setup:"),
          ]
    s += B(["It <b>checks your computer</b>: processor, graphics card, and which video encoders really work. It picks the fastest "
            "one for working renders. The final export always uses the same high-quality setting, so the result looks the same on "
            "any computer.",
            "It <b>installs what is missing</b>, asking first: FFmpeg and yt-dlp; Python with Whisper (speech to text); for retouch, "
            "blur and the mouth check, MediaPipe and OpenCV with Google's face and hand models. Optional: Node (animated graphics), "
            "a noise-removal model, and a cutout tool for covers with products.",
            "It <b>asks a few questions</b> it can't detect, all in one message: your cameras and whether you shoot Log, your "
            "languages, the brands or channels you make videos for, where to keep working files and finished videos, whether to "
            "remove every pause or keep a natural pace, and which country you film in (for the right frame rate under your lights).",
            "It <b>creates the folders</b> for you. Nobody makes folders by hand. It checks that the work folder is not inside "
            "OneDrive, iCloud, Dropbox or Google Drive, where big videos time out.",
            "It <b>saves your answers</b> in <font name='Courier'>~/.video-editor/my-setup.md</font>, outside the skill, so updating "
            "never deletes them, and ends by showing what it can do."])
    s += [note("Already installed the old way?", [
        "If you copied a <font name='Courier'>video-editor</font> folder into <font name='Courier'>~/.claude/skills/</font> before, say "
        "<b>\"update my video-editor skill\"</b>. Claude updates that copy, installs the plugin, backs up the old folder and removes "
        "it, so Claude does not find the skill twice. Your settings stay as they are."])]
    s += [P("Log footage", h2),
          P("If your camera shoots Log (Apple Log, S-Log, V-Log, C-Log...), the picture looks grey and flat until it is converted with "
            "your camera maker's official LUT. You download that file yourself; Claude tells you which one and where it goes.")]

    # ------------------------------------------------------------------ 3
    s += [CondPageBreak(170 * mm), P("3. Your first edit, step by step", h1),
          P("Ask in plain words. For example:"),
          C("edit this video for Reels and TikTok: ~/Videos/serum-take.mp4"),
          P("A link works too: give a YouTube, Instagram or TikTok link of a video you own, and Claude downloads it first.")]
    s += grid([["Step", "What happens", "What you do"],
               ["1. Questions", "For a new brand, four questions: who the video is for, where it is going, what you want viewers to do "
                "at the end, and clean cut or extras. If you have used the skill before, you get <b>one line</b> to confirm instead.",
                "Answer, or say \"as usual\""],
               ["2. A safe copy", "Claude copies the original into a project folder and works only on the copy.", "Nothing"],
               ["3. Transcript and cuts", "It writes every word with its time, then removes retakes, pauses, \"um\"s and held "
                "sounds. It checks every cut by its sound, so no word is clipped in half.", "Tell it if you want more or fewer pauses"],
               ["4. Extras", "It suggests 2 or 3 extras that fit <i>this</i> video, each with the moment and the reason: a "
                "product tag where you name a product, an animated title for a strong opening line.", "Pick, or say \"clean cut\""],
               ["5. The plan", "Claude shows the storyboard: scene by scene, what is said and what is on screen (chapter 5).",
                "Approve scene by scene"],
               ["6. Draft", "A draft with titles, captions and sound, <b>before</b> the slow retouch step, so you can settle the "
                "cut and the graphics first (chapter 7).", "Watch and say what to change"],
               ["7. Look", "Retouch, background blur and extras you chose, if any. Then graphics, captions and sound go on.",
                "Look at the check frames"],
               ["8. Checks and export", "Claude checks the export for problems nobody would think to look for (chapter 10), "
                "fixes what it finds, and exports.", "Watch the result"],
               ["9. Ready to post", "A caption, hashtags and a cover image, saved with the video.", "Pick the cover frame"]],
              [28, 100, 42])
    s += [P("Where things go", h2),
          P("Each video gets its own folder inside your work folder. Your original stays where it was. Finished videos go to the "
            "folder you chose at setup, or next to the original, and are never overwritten: a second version is named "
            "<font name='Courier'>-v2</font>, <font name='Courier'>-v3</font>. Inside the project folder, Claude keeps a "
            "<font name='Courier'>project.md</font> that records what is done, so you can <b>stop and continue in a new "
            "conversation</b> without redoing slow work.")]

    # ------------------------------------------------------------------ 4
    s += [CondPageBreak(150 * mm), P("4. What you can ask for", h1),
          P("You do not need to remember this list. Ask <b>\"what can you do?\"</b> and Claude shows a menu in your language, and before "
            "each edit it suggests what fits that video. Ask for anything by name.")]
    s += grid([["Area", "Examples"],
               ["Cleaning up", "Remove retakes, pauses, \"um\"s and silent stretches · 2 or 3 openings and endings to choose from · speed up "
                "delivery slightly · split one long recording into several videos · edit several videos in one go"],
               ["Text and graphics", "Captions in your brand's style, or with each word lit up as you say it · animated title · big "
                "letters behind you, with you in front · product name and price tag · your product's photo popping in when you name it · "
                "animated emojis · handle and logo · end card"],
               ["Explaining things", "A checklist for \"three things\" · steps for a process · a name bar · a quote card · a countdown · a "
                "percentage on a filling ring · bars for numbers · a key phrase on a marker sweep · a subscribe button · section "
                "titles · notifications · picture in picture · a web page, number tiles, before and after · for AI videos, tool "
                "cards, an AI chat window and animated diagrams"],
               ["Look", "Colour boost for dull footage · white balance corrected · fixes for dark or grainy footage · skin softening · "
                "light beautify · teeth whitening · background blur that keeps products sharp · pixelated faces of other people · a part in "
                "black and white · a slow push in on your face · punch-in zooms · Log conversion"],
               ["Sound", "Background noise and hum removal · voice polish · voice leveling · sound effects"],
               ["Script first", "Five video ideas with a hook each; then a script with chapters, screen recordings and Shorts marked; "
                "after you film, it keeps the best take of each line"],
               ["YouTube", "Shorts cut from a horizontal video that follow your face · screen recordings with smooth zooms · chapters · "
                "thumbnails"],
               ["Camera check", "Reads how each video was recorded and tells you once what to change next time: frame rate for your "
                "country's lights, shutter, 4K, Bluetooth sound, HDR, front camera"],
               ["Ready to post", "Vertical and wide versions · a report of the edit in numbers · caption, hashtags and cover · "
                "a cover with pictures of your products · a brand sheet"]], [32, 138])
    s += [box("Phrases that work", [
        "\"Edit this video for Reels.\" · \"Make the title bigger.\" · \"Less blur.\" · \"Always put my logo bottom right.\" · "
        "\"Add a product tag where I say Glow Serum.\" · \"Show me the storyboard.\" · \"Edit this like this reel: (link).\" · "
        "\"What can you do?\""])]

    # ------------------------------------------------------------------ 5
    s += [CondPageBreak(130 * mm), P("5. Approving the plan: the storyboard", h1),
          P("If you ask for a storyboard, or the edit has choices you should see, Claude shows the plan scene by scene before "
            "anything is exported. A scene is one beat of the finished video, such as a sentence or a short run of sentences."),
          P("As a table in the chat", h2)]
    s += grid([["#", "Time", "They say", "On screen", "Job", "Status"],
               ["1", "0.0-2.4", "Stop doing this to your skin", "Close-up, big title", "hook", "approved"],
               ["2", "2.4-9.0", "Mistake one: using it every day", "Caption highlight, a 1 badge", "point", "waiting"],
               ["3", "9.0-12.0", "Follow me for part two", "End card", "ask", "waiting"]], [8, 20, 52, 44, 16, 30])
    s += [P("Each scene has a <b>job</b> (hook, point, proof, demo, turn, payoff, ask). A scene with no job is a candidate to cut. "
            "Reply in one line:"),
          C("OK 1, 2; change 3: shorter, no end card"),
          P("Only the scenes you name are approved, and only the scenes you mark are changed. Silence approves nothing.")]
    s += [P("As a page in your browser", h2),
          P("When there is a draft video, Claude can also make a page called <font name='Courier'>storyboard.html</font> and tell you "
            "where it is. Double-click it. It needs no internet connection and sends nothing anywhere."),
          *B(["Your draft plays in a phone-shaped frame, with a strip of numbered scenes you can click.",
              "Each scene has a picture, the spoken line, what is on screen, and buttons: <b>OK</b>, <b>Change</b> (with a box for what "
              "to change) and <b>Watch</b>.",
              "<b>Show safe zone</b> dims roughly where app buttons, the caption and the search bar sit. It is an approximation: "
              "apps differ.",
              "The box at the bottom builds your answer. Press <b>Copy my answer</b> and paste it into the chat. (A web page can't write to "
              "your project, so the paste is how Claude hears you.)"]),
          P("What approval protects", h2),
          P("An approval belongs to the scene <b>as you saw it</b> (its length, its words and its picture). If Claude changes a scene "
            "afterwards, it shows as \"changed since your OK\" and asks again. Moving a scene earlier or later because something "
            "before it was cut does not count as a change. Captions style, loudness and colour tuning do not need a new OK."),
          P("Before the <b>final export</b>, Claude runs a check: if any scene is unapproved or changed, it does not export and "
            "tells you which. Previews and test renders are never held up. If you want to skip it, say <b>\"export anyway\"</b>: "
            "Claude records that and carries on. With no storyboard, nothing is checked and everything works as before.")]

    # ------------------------------------------------------------------ 6
    s += [CondPageBreak(100 * mm), P("6. Editing like another video", h1),
          P("Give Claude a video or reel and say \"edit it like this\". A reference sets how fast the video moves as well as how it "
            "looks, so Claude measures it instead of judging by eye."),
          *B(["<b>It studies the look</b>: the colours, the type, how captions highlight words, the layouts, what graphics appear, "
              "how it opens and ends. It writes that down and tells you which of your saved looks fits and what differs.",
              "<b>It measures the pace</b>: how often the picture changes each second, the longest stretch where nothing changes, "
              "words per second, and when the first word comes.",
              "<b>After the edit it measures yours</b> and compares. If your edit is within about 20% on every number it says so. "
              "If not, it lists what differs and what to try: more changes on stressed words, something on screen in the longest still "
              "stretch."]),
          P("What it borrows, and what it never does", h2),
          P("It borrows <b>format, type and pacing only</b>. It never reuses another creator's lines, titles, music or footage. "
            "Downloaded references are for private study only, kept in the project folder, and Claude offers to delete them when "
            "the edit is done. Only use references you may study."),
          note("Good to know", [
              "The numbers describe pace, not quality: a calm video is not wrong. If you want yours calmer on purpose, say so and "
              "Claude moves on. Compare like with like: a talking head against a montage is not a fair comparison."]),
          P("Brand sheets", h2),
          P("The first time you edit for a brand, Claude can offer a <b>brand sheet</b>: one page showing your fonts, colours and caption "
            "styles, handy to share with anyone who makes graphics for you. You can base it on an account you like (it studies its "
            "last few videos), a Canva brand kit, your website, or only what is already saved. It opens offline and is updated whenever "
            "a brand setting changes.")]

    # ------------------------------------------------------------------ 7
    s += [CondPageBreak(90 * mm), P("7. Quicker changes", h1),
          P("Rendering video is slow, and a small change used to mean redoing a lot. Three things make changes quicker.")]
    s += [P("Only what changed is redone", h2),
          P("Claude keeps a record of each slow step that is finished (the retouch, each graphic, the letters behind you) and what "
            "each one was made from. When you change something, it redoes only the steps that read it. Change a title's text and the "
            "title and the final video are redone, but the retouch is not. If anything it depends on changed, it says why."),
          P("A quick preview of one stretch", h2),
          P("To judge a change without waiting for the whole video, Claude makes a <b>half-size preview of just that stretch</b>, "
            "with half a second either side, with the graphics, captions and sound in place. It is for timing, position and sound. "
            "It is <b>not the finished video</b>: the real export is always made in full and checked."),
          P("The slowest step comes last", h2),
          P("Retouch and background blur are the slowest part, and they are tied to the exact picture they were made on: change a cut "
            "or the colour afterwards and they must be rebuilt. So Claude settles the cut, the sound, the fillers and the graphics "
            "first, shows you a draft <b>without</b> retouch, and builds the retouch only once you have approved. Graphics, captions "
            "and sound can still change afterwards without redoing it."),
          note("One exception", [
              "If anyone but you is recognisable in the footage (bystanders, customers, children), the faces are pixelated "
              "<b>before</b> any draft is shown, so no preview ever shows them. In that case the retouch comes first, as it used to. "
              "Pixelating hides faces only: voices, name tags and licence plates stay, and a small, side-on or turned-away face can be missed."]),
          P("Faster on a better computer", h2),
          P("A faster processor shortens the slow steps: transcription, the main renders, retouch masks and animated graphics. "
            "Retouch masks can also be built on several processor cores at once, which was about twice as fast on four cores in a "
            "test. The result is very close to the single-core one but not identical where the face tracker loses the face for a moment. "
            "Claude can check this on your own footage first (a built-in comparison) and falls back to the single-core method if the "
            "two differ. Your computer's power matters: on a laptop, plug it in, because battery mode can slow long jobs.")]

    # ------------------------------------------------------------------ 8
    s += [CondPageBreak(70 * mm), P("8. Several videos at once", h1),
          P("At the start of the first edit in a session, Claude asks once whether this is the only video or whether more are "
            "waiting. If you have several, it can edit them together."),
          *B(["You answer the questions <b>once</b>, for all of them: brand, platform, openings and endings, extras, fillers.",
              "Each video gets its own folder and runs the normal edit, <b>two at a time</b> so the computer is not overloaded.",
              "You then see <b>every cut plan and draft in one list</b> and approve or change each one.",
              "Only after your approval does Claude make the final exports, two at a time.",
              "If one video fails, the others carry on, and Claude tells you which and why."]),
          P("Editing one video at a time works exactly as before. Say \"it's only this one\" and Claude does not ask again in that "
            "session.")]

    # ------------------------------------------------------------------ 9
    s += [CondPageBreak(110 * mm), P("9. Your settings, brands and corrections", h1),
          P("Everything the skill remembers about you is in <font name='Courier'>~/.video-editor/</font>, outside the skill, so "
            "updates never touch it."),
          ]
    s += grid([["File or place", "What it holds"],
               ["my-setup.md", "Your computer, encoders, tools, cameras, folders, languages, and one section per brand: colours, fonts, "
                "caption look, logos, end card, usual platforms, usual call to action, zooms, look defaults. You can edit it by hand, or "
                "just ask Claude to change something."],
               ["word-fixes.json", "Words a transcriber always gets wrong (brand names, products, foreign words), applied to every video"],
               ["skill-issues.md", "Problems Claude logged so the skill can be fixed (chapter 11)"],
               ["retouch.json (in a video's folder)", "Retouch levels for that one video only"],
               ["project.md (in a video's folder)", "What is done for that video, your choices and approvals, so you can continue later"]],
              [48, 122])
    s += [P("Changing how videos are edited", h2),
          P("Just ask: \"less blur\", \"too slow\", \"always put the logo here\". Claude makes the change and writes a dated one-line note "
            "in your settings, so it never asks again. It records what you said, not a guess at why."),
          P("Correcting a word", h2),
          P("If a word is spelled wrong in the captions (a brand, a product, a foreign word), say so. Claude fixes it for this video "
            "and asks once whether to remember it for every video. If yes, it is saved and applied from then on."),
          P("Defaults for a brand", h2),
          P("After the first transcript for a brand, Claude asks once about straight cuts or small punch-in zooms, and whether colour "
            "boost, skin softening, beautify, teeth whitening and background blur should be applied to every video, or only when "
            "you ask. It shows before-and-after frames from your own footage. Defaults you set to \"every video\" are applied "
            "without asking again."),
          note("Skin softening and skin tones", [
              "The skin mask was tuned on light-to-medium skin. On the first retouch for each person, Claude checks the mask on a "
              "frame and adjusts it. If skin looks wrong, say the time and Claude fixes the video and logs it."])]

    # ------------------------------------------------------------------ 10
    s += [CondPageBreak(130 * mm), P("10. What gets checked for you", h1),
          P("Claude checks these on every edit, and fixes what it finds before telling you the video is done.")]
    s += grid([["Check", "What it catches"],
               ["Every cut, before rendering", "A word clipped in half, a scrap of a removed word, a cut that flashes by"],
               ["The export", "Black frames, a stray single frame left by a cut, picture and sound that end at different times, sound "
                "that cuts out, missing colour tags (faces look darker and redder without them), words clipped at a cut"],
               ["The opening", "A black first frame, a clipped first word, silence before you speak, a sound effect on your first "
                "word, nothing to read with the sound off. It also shows you the words of the first 3 seconds and asks: is that the "
                "promise or the question, not a greeting?"],
               ["App buttons", "On vertical video, captions, titles or tags hidden under TikTok, Reels or Shorts buttons"],
               ["Captions", "Two or more words flashing by in under 0.8 s, captions faster than about 21 letters a second, captions that "
                "would wrap to more than two lines"],
               ["Faces and zooms", "A zoom that would cut off the top of your head: that shot stays unzoomed"],
               ["The edit in numbers", "Length before and after, pieces kept, retakes and fillers removed, pauses left, loudness and "
                "true peak, picture size and frame rate"]], [40, 130])
    s += [P("The fix loop", h2),
          P("The export and opening checks run together and name what to fix for each finding, such as \"a cut left one stray "
            "frame\" or \"the first word starts too soon\". Claude fixes it, exports again and checks again. If the same failure comes "
            "back <b>three times</b>, it stops and tells you what fails and what it tried, instead of looping. Warnings (not failures) "
            "are told to you in one line.")]

    # ------------------------------------------------------------------ 11
    s += [CondPageBreak(100 * mm), P("11. Updates, problems and privacy", h1),
          P("Updating", h2),
          P("Updates arrive through Claude Code's plugin system. Type <font name='Courier'>/plugin</font>, open <b>Marketplaces</b>, "
            "choose <b>malenaaza</b> and update, or turn on <b>auto-update</b> there once. Then start a new session. If you allow it "
            "(it asks once), Claude also checks once a week and tells you in one line when a newer version exists. That check only "
            "contacts GitHub and sends nothing about you. To see your version, ask \"which version of the skill do I have?\"."),
          P("Please do not edit the skill's own files. Preferences go in your settings: ask Claude and it saves them there."),
          P("When something looks or sounds wrong", h2),
          P("Say what and when: <i>\"the skin looks bad at 3:32\"</i>, <i>\"a word got cut\"</i>. Claude keeps fixing the video in front "
            "of you, and also logs the problem: it saves the frame (or a few seconds of audio) in the project folder, writes an entry in "
            "<font name='Courier'>skill-issues.md</font>, and tells you in one line. Those frames show your face and voice, so they stay "
            "on your computer."),
          P("Reporting to the author", h2),
          P("Claude offers once: \"Do you want to send this to the skill's author, so it gets fixed for everyone?\" If you say yes, it "
            "writes the report on your computer, removes your home folder path and user name, <b>shows it to you</b>, and gives you a link "
            "to a pre-filled GitHub issue (or an email). <b>Nothing is sent unless you send it yourself.</b> Frames, audio and video are "
            "never included, and GitHub issues are public. You can suggest ideas the same way."),
          P("Privacy at a glance", h2),
          *B(["Your videos, audio, transcripts, frames, masks and exports never leave your computer.",
              "The internet is used to install tools (with your OK), to download model files once, to check for updates (only if you "
              "said yes), to download a video when you give a link, and by Claude when it searches the web for hashtags.",
              "The full statement is in <font name='Courier'>PRIVACY.md</font> in the repository."])]

    # ------------------------------------------------------------------ 12
    s += [CondPageBreak(150 * mm), P("12. If something goes wrong", h1)]
    s += grid([["What you see", "What to do"],
               ["Claude does not seem to know the skill", "Restart Claude Code after installing. Type /plugin to check that video-editor is "
                "installed. If you also have an old copy in ~/.claude/skills/, say \"update my video-editor skill\" so it is "
                "removed and Claude does not find it twice."],
               ["It asks to install something", "That is normal on first use. Say yes to what you are comfortable with; it explains "
                "what each tool is for."],
               ["It is slow on a laptop", "Plug it in. On battery, long jobs (transcription, retouch, export) can take much longer."],
               ["Big files fail or time out", "Check that your work folder is not inside OneDrive, iCloud, Dropbox or Google Drive, and "
                "that there is free disk space. Ask Claude to check the folder."],
               ["The footage looks grey and flat", "It may be Log. Tell Claude your camera; you download the camera maker's official LUT."],
               ["A brand name is spelled wrong in captions", "Tell Claude the right spelling and say yes when it offers to remember it."],
               ["Skin, blur or a word looks wrong at a time in the video", "Tell Claude the time and what you see (chapter 11). "
                "It fixes it and logs it."],
               ["Faces of other people are visible", "Tell Claude before the draft that others appear: it pixelates them first. It cannot "
                "hide voices, name tags or licence plates."],
               ["The export check keeps failing", "After three tries Claude stops and tells you why. Share that with it; you can also "
                "report it (chapter 11)."],
               ["Claude changed something you had approved", "It should show the scene as \"changed since your OK\" and ask again. If it "
                "did not, say so: that is worth reporting."]], [55, 115])
    s += [P("A note on what is tested", h2),
          P("The skill was developed and used on Windows 11 with an Intel laptop, on Spanish and English videos. Settings for NVIDIA, AMD "
            "and Apple encoders, CUDA transcription, and macOS and Linux commands are included but have not been tested on real "
            "hardware. Every encoder is test-encoded before use, so a setting that does not work on your machine is never picked.")]

    # ------------------------------------------------------------------ 13
    s += [CondPageBreak(110 * mm), P("13. Quick reference", h1),
          P("Words to say", h2)]
    s += grid([["To", "Say"],
               ["Start an edit", "edit this video for Reels and TikTok: (file or link)"],
               ["See the options", "what can you do?"],
               ["See the plan", "show me the storyboard"],
               ["Approve and change scenes", "OK 1, 2; change 3: shorter"],
               ["Skip the approval check", "export anyway"],
               ["Copy another video's style", "edit this like this reel: (link)"],
               ["Look at one stretch", "show me a preview of 12 to 18 seconds"],
               ["Several videos", "I have three videos: edit them together"],
               ["Change a habit", "less blur / always put my logo here / too slow"],
               ["Check your version", "which version of the skill do I have?"],
               ["Update", "update my video-editor skill"],
               ["Report a problem", "say what looks wrong and when; accept the offer to report it"]], [55, 115])
    s += [P("Behind the scenes", h2),
          P("You never need to run these. They are the new tools Claude uses in this version, in case you are curious.")]
    s += grid([["Tool", "What it does"],
               ["storyboard.py", "Keeps the storyboard, your approval scene by scene, the page, and the check before the final export"],
               ["pace.py", "Measures how fast a video moves and compares your edit with a reference"],
               ["stage.py", "Remembers which slow steps are finished and what they were made from"],
               ["section.py", "Makes a quick half-size preview of one stretch"],
               ["finalcheck.py", "Runs the export and opening checks together and counts the fix rounds"],
               ["retouch/maskpar.py", "Builds the retouch masks on several cores at once, with a comparison against the single-core way"]], [52, 118])
    s += [Spacer(1, 6), P("Questions, bugs and ideas: github.com/malenaaza/video-editor-skill/issues", small)]
    return s


def build():
    doc = Manual(OUT)
    doc.multiBuild(story())
    print(f"Wrote {OUT} for version {VERSION}")


if __name__ == "__main__":
    build()
