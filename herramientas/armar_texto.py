#!/usr/bin/env python3
"""Arma un Reel vertical SIN voz: tomas + sonido del juego + textos grandes en pantalla.

Uso: python3 armar_texto.py plan.json
plan.json: {"salida", "titulo", "fuente", "tomas": [...como armar.py...],
            "textos": [{"de": 0, "a": 2.5, "texto": "ME FALTÓ UN SEGUNDO…", "color": "amarillo"}],
            "antes": "salida/otro.mp4" (opcional: video que se pega después)}
"""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from armar import run, dur, has_audio, ass_time, W, H, FPS

COL = {"blanco": "&H00FFFFFF&", "amarillo": "&H0030D0FF&", "verde": "&H004CFF5C&", "rojo": "&H004040FF&"}


def parte(src, t, out):
    z = t.get("zoom", 1.0); x = t.get("x", 0.5)
    if t.get("girar"):
        cw = f"iw/{z}"; ch = f"iw*16/9/{z}"
    else:
        cw = f"ih*9/16/{z}"; ch = f"ih/{z}"
    gir = "transpose=2," if t.get("girar") else ""
    if t.get("tarjeta"):
        vf = (f"{gir}split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:2,eq=brightness=-0.08[bg];"
              f"[b]crop=iw*{t.get('ancho', 0.62)}:ih,scale={W}:-2:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,fps={FPS},setsar=1")
    else:
        vf = f"{gir}crop={cw}:{ch}:(iw-{cw})*{x}:(ih-{ch})*{t.get('y', 0.5)},scale={W}:{H}:flags=lanczos,unsharp=5:5:0.6,fps={FPS},setsar=1"
    af = "aresample=48000"
    if t.get("lento"):
        vf += f",setpts={t['lento']}*PTS"
        af += f",atempo={1/t['lento']:.3f}"
    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(t.get("desde", 0)), "-i", src]
    if not has_audio(src):
        cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    cmd += ["-t", str(t["dur"]), "-vf", vf, "-af", af, "-ac", "2", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out]
    run(cmd)


def main():
    plan = os.path.abspath(sys.argv[1]); base = os.path.dirname(plan)
    P = json.load(open(plan, encoding="utf-8"))
    rel = lambda p: p if os.path.isabs(p) else os.path.join(base, p)
    tmp = tempfile.mkdtemp(prefix="armart_")
    partes = []
    for k, t in enumerate(P["tomas"]):
        out = os.path.join(tmp, f"p{k:02d}.mp4"); parte(rel(t["archivo"]), t, out); partes.append(out)
    with open(os.path.join(tmp, "l.txt"), "w") as f:
        f.writelines(f"file '{p}'\n" for p in partes)
    junto = os.path.join(tmp, "junto.mp4")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "l.txt"), "-c", "copy", junto])
    total = dur(junto)
    ass = os.path.join(tmp, "t.ass")
    ev = [f"Dialogue: 1,{ass_time(0)},{ass_time(total)},Titulo,,0,0,0,,{P.get('titulo', 'JUEGO: Burbujas para Criaturas')}"]
    for x in P["textos"]:
        c = COL[x.get("color", "blanco")]
        pop = r"{\fscx70\fscy70\t(0,120,\fscx108\fscy108)\t(120,200,\fscx100\fscy100)\c" + c + "}"
        pos = "Abajo" if x.get("abajo") else "Gancho"
        ev.append(f"Dialogue: 0,{ass_time(x['de'])},{ass_time(min(x['a'], total))},{pos},,0,0,0,,{pop}{x['texto'].upper()}")
    with open(ass, "w", encoding="utf-8") as f:
        f.write(f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Gancho,Lilita One,118,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,10,5,8,70,70,420,1
Style: Abajo,Lilita One,104,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,9,5,2,70,70,520,1
Style: Titulo,Lilita One,64,&H00FFFFFF,&H00FFFFFF,&H00381060,&H00381060,0,0,0,0,100,100,0,0,3,16,0,8,40,40,150,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n")
    fuente = rel(P.get("fuente", "fuentes/LilitaOne-Regular.ttf"))
    salida = rel(P["salida"]); os.makedirs(os.path.dirname(salida), exist_ok=True)
    cuerpo = os.path.join(tmp, "cuerpo.mp4") if P.get("despues") else salida
    run(["ffmpeg", "-y", "-v", "error", "-i", junto, "-filter_complex",
         f"[0:v]ass={ass}:fontsdir={os.path.dirname(fuente)}[v];[0:a]acompressor=threshold=-18dB:ratio=3,loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000[a]",
         "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-crf", "21", "-maxrate", "5M", "-bufsize", "10M",
         "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", cuerpo])
    if P.get("despues"):   # pega otro video ya terminado al final (mismo formato)
        run(["ffmpeg", "-y", "-v", "error", "-i", cuerpo, "-i", rel(P["despues"]), "-filter_complex",
             "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]", "-c:v", "libx264",
             "-preset", "slow", "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
             "-movflags", "+faststart", salida])
    print("listo:", salida, f"{dur(salida):.1f}s")


if __name__ == "__main__":
    main()
