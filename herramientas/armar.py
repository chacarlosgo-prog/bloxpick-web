#!/usr/bin/env python3
"""Arma un video vertical 1080x1920 con tomas de Roblox Studio, voz y subtítulos.

Uso:  python3 armar.py plan.json
plan.json:
{
  "salida": "salida/intro_es.mp4",
  "voz": "voz/es_intro_Jorge_mas15.mp3",          # mp3 de voz.py
  "tiempos": "voz/es_intro_Jorge_mas15.json",      # json de voz.py (palabras con inicio/fin)
  "titulo": "JUEGO: Burbujas para Criaturas",
  "fuente": "fuentes/LilitaOne-Regular.ttf",
  "volumen_juego": 0.18,                           # sonido del juego debajo de la voz
  "clave": ["burbuja", "guardián", "Cosmos"],      # palabras que se pintan de color
  "tomas": [ {"archivo": "tomas/a.mp4", "desde": 0.5, "dur": 2.6, "x": 0.5, "zoom": 1.0}, ... ]
}
"x" = centro horizontal del recorte 9:16 (0 a 1). "zoom" > 1 acerca.
Las rutas son relativas al plan. Si las tomas suman menos que la voz, la última se alarga.
"""
import json, os, re, subprocess, sys, tempfile, unicodedata

W, H, FPS = 1080, 1920, 30


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit("ffmpeg falló:\n" + " ".join(cmd) + "\n" + r.stderr[-2000:])


def dur(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return float(r.stdout.strip())


def has_audio(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    return bool(r.stdout.strip())


def ass_time(t):
    t = max(0, t)
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    return re.sub(r"[^a-z0-9ñ]", "", "".join(c for c in w if unicodedata.category(c) != "Mn"))


def subtitulos(palabras, titulo, fuente_nombre, clave, total):
    clave = {norm(c) for c in clave}
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,{fuente_nombre},100,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,8,4,2,50,50,560,1
Style: Titulo,{fuente_nombre},64,&H00FFFFFF,&H00FFFFFF,&H00381060,&H00381060,0,0,0,0,100,100,0,0,3,16,0,8,40,40,150,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = [f"Dialogue: 1,{ass_time(0)},{ass_time(total)},Titulo,,0,0,0,,{titulo}"]
    # grupos de hasta 3 palabras; se corta en puntuación
    grupos, g = [], []
    for k, p in enumerate(palabras):
        if g and (sum(len(q["palabra"]) + 1 for q in g) + len(p["palabra"]) > 15 or p["inicio"] - g[-1]["fin"] > 0.3):
            grupos.append(g); g = []
        g.append(p)
        if len(g) == 3 or re.search(r"[.,:;?!…]$", p["palabra"]):
            grupos.append(g); g = []
    if g:
        grupos.append(g)
    for gi, g in enumerate(grupos):
        fin_grupo = grupos[gi + 1][0]["inicio"] if gi + 1 < len(grupos) else g[-1]["fin"] + 0.4
        for i, p in enumerate(g):
            ini = p["inicio"]
            fin = g[i + 1]["inicio"] if i + 1 < len(g) else fin_grupo
            if fin - ini < 0.05:
                continue
            partes = []
            for j, q in enumerate(g):
                txt = q["palabra"].upper().replace("{", "").replace("}", "")
                if j == i:
                    col = "&H0030D0FF&" if norm(q["palabra"]) not in clave else "&H004CFF5C&"
                    partes.append(r"{\c" + col + r"\fscx112\fscy112}" + txt + r"{\c&H00FFFFFF&\fscx100\fscy100}")
                else:
                    partes.append(txt)
            pop = r"{\fad(0,0)\t(0,80,\fscx106\fscy106)\t(80,160,\fscx100\fscy100)}" if i == 0 else ""
            ev.append(f"Dialogue: 0,{ass_time(ini)},{ass_time(fin)},Sub,,0,0,0,,{pop}{' '.join(partes)}")
    return head + "\n".join(ev) + "\n"


def main():
    plan_path = os.path.abspath(sys.argv[1])
    base = os.path.dirname(plan_path)
    P = json.load(open(plan_path, encoding="utf-8"))
    rel = lambda p: p if os.path.isabs(p) else os.path.join(base, p)
    voz = rel(P["voz"])
    palabras = json.load(open(rel(P["tiempos"]), encoding="utf-8"))["palabras"]
    total = dur(voz) + P.get("cola", 0.6)
    tmp = tempfile.mkdtemp(prefix="armar_")

    # 1) cada toma -> vertical 1080x1920, misma fps, con audio (o silencio)
    tomas = P["tomas"]
    suma = sum(t["dur"] for t in tomas)
    if suma < total:
        tomas[-1]["dur"] += total - suma
    partes = []
    for k, t in enumerate(tomas):
        src = rel(t["archivo"])
        z = t.get("zoom", 1.0); x = t.get("x", 0.5)
        if t.get("girar"):   # tras girar el cuadro es alto y angosto: se recorta a lo alto
            cw = f"iw/{z}"; ch = f"iw*16/9/{z}"
        else:
            cw = f"ih*9/16/{z}"; ch = f"ih/{z}"
        gir = "transpose=2," if t.get("girar") else ""   # tomas grabadas con PromoRoll (cámara girada 90°)
        if t.get("tarjeta"):
            # toma horizontal con UI: se ve completa al centro sobre un fondo desenfocado
            vf = (f"{gir}split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:2,eq=brightness=-0.08[bg];"
                  f"[b]crop=iw*{t.get('ancho', 0.62)}:ih,scale={W}:-2:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,fps={FPS},setsar=1")
        else:
            crop = f"crop={cw}:{ch}:(iw-{cw})*{x}:(ih-{ch})*{t.get('y', 0.5)}"
            vf = f"{gir}{crop},scale={W}:{H}:flags=lanczos,unsharp=5:5:0.6,fps={FPS},setsar=1"
        if t.get("lento"):
            vf += f",setpts={t['lento']}*PTS"
        out = os.path.join(tmp, f"p{k:02d}.mp4")
        cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(t.get("desde", 0)), "-i", src]
        if not has_audio(src):
            cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        cmd += ["-t", str(t["dur"]), "-vf", vf, "-af", "aresample=48000", "-ac", "2",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-shortest", out]
        run(cmd)
        partes.append(out)

    lista = os.path.join(tmp, "lista.txt")
    with open(lista, "w") as f:
        for p in partes:
            f.write(f"file '{p}'\n")
    junto = os.path.join(tmp, "junto.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lista, "-c", "copy", junto])

    # 2) subtítulos ASS
    fuente = rel(P.get("fuente", "fuentes/LilitaOne-Regular.ttf"))
    ass = os.path.join(tmp, "subs.ass")
    with open(ass, "w", encoding="utf-8") as f:
        f.write(subtitulos(palabras, P.get("titulo", "JUEGO: Burbujas para Criaturas"), "Lilita One",
                           P.get("clave", []), total))

    # 3) mezcla: voz al frente, juego bajito, normalizado
    salida = rel(P["salida"])
    os.makedirs(os.path.dirname(salida), exist_ok=True)
    vj = P.get("volumen_juego", 0.18)
    fc = (f"[0:v]ass={ass}:fontsdir={os.path.dirname(fuente)}[v];"
          f"[0:a]volume={vj}[ja];[1:a]aresample=48000,volume=1.0[va];"
          f"[ja][va]amix=inputs=2:duration=first:normalize=0,"
          f"acompressor=threshold=-18dB:ratio=3:attack=5:release=120,loudnorm=I=-14:TP=-1.5:LRA=9[a]")
    run(["ffmpeg", "-y", "-v", "error", "-i", junto, "-i", voz, "-filter_complex", fc,
         "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}",
         "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "5M", "-bufsize", "10M", "-pix_fmt", "yuv420p", "-r", str(FPS),
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", salida])
    print("listo:", salida, f"{dur(salida):.1f}s")


if __name__ == "__main__":
    main()
