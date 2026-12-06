# engine-real: videos de World Revealed Daily con clips reales (Pexels / NASA) + voz Dennis
Creado el 2026-12-06 (Video 29, volcanes). Los scripts son una PLANTILLA: hay que adaptar a cada tema lo marcado como EDITAR.

## Restaurar en una sesion nueva
git clone --depth 1 https://github.com/ivanovick500/empire-gta-videos.git /tmp/r
mkdir -p /home/claude/work/UE/Video-NN_slug /home/claude/work/avatar
cp -r /tmp/r/engine-real/* /home/claude/work/UE/Video-NN_slug/ && cp /tmp/r/engine-real/avatar.png /home/claude/work/avatar/avatar.png
(Las fuentes Anton e Inter vienen con el sistema. build3.py lee /home/claude/work/avatar/avatar.png.)

## Archivos
- mk_ass_v3.py: subtitulos ASS (palabra actual en ambar), sellos, pastilla FACT n/5, chip + FOLLOW y tarjeta final. Lee words_asr.json, escribe subs.ass y timing.json.
  EDITAR: indices de palabra (SC = palabras One..Five, ENDC = palabra de la pregunta final), lista ST de sellos (texto, primera y ultima palabra) y las 5 escenas.
- plan3.py: tabla PLAN de planos (nombre, archivo, inicio, tipo L=horizontal recortado 9:16 / V=vertical nativo / S=foto con Ken Burns, fx) -> shots.json. Las duraciones salen de timing.json. EDITAR PLAN.
- build3.py: render final (libx264 CRF 17, AAC 256k). Uso: python3 -u -I build3.py salida.mp4 fast
- kb.py + kb.json: Ken Burns para fotos NASA (>= 2400 px) -> kb/*.mp4
- pxdl.py + px_files.json: descarga de clips de Pexels por id (prev = 960x540 para elegir, best = 4K). Los nombres de archivo de cada clip se leen de la pagina del video en pexels.com (navegador integrado del usuario).
- mk_grad.py / grad.png: degradado inferior para subtitulos y credito. avatar.png: logo de la tarjeta final.
- clips_y_licencias_EJEMPLO.md: registro de clips, creadores y licencias (obligatorio en cada video).

# Video T2 (volcanes, imagenes y videos reales) - pipeline con voz Dennis
Voz elegida por el usuario (2026-12-06): Dennis, Speko -> Inworld, model inworld-tts-2, speed 0.79 (155 palabras = 64.2 s).
Samples de voces: /home/claude/work/voces (1-5 mujer/hombre, 6-9 hombres calmados). Kyle = voz anterior (carpeta _old_kyle).

Orden para cambiar de voz o texto:
1. audio_synthesize (texto = narr_text.txt) -> narr_raw.wav ; audio_transcribe con word_timestamps -> words_asr.json ([texto, start_ms, end_ms] x 155)
2. audio: adelay 350 ms + acompressor + loudnorm 2 pasadas a -14.8 LUFS -> narr_ln.wav (64.6 s)
3. python3 -I mk_ass_v3.py   -> subs.ass + timing.json (escenas, sellos y cortes anclados a indices de palabra)
4. python3 -u -I plan3.py    -> shots.json (duracion de cada plano sale de timing.json) + _preview.jpg
5. python3 -u -I build3.py out.mp4 fast  (~3 min)
Entregado: world-revealed-daily-T1-volcanoes-HQ-voz-Dennis.mp4 (64.6 s, 1080x1920, 30 fps, -14.8 LUFS)
