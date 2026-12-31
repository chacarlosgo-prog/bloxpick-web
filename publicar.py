#!/usr/bin/env python3
"""Publica un Reel en la cuenta de Instagram bloxpick con la Graph API.

Uso:
  python3 publicar.py videos/mi_video.mp4 "Texto del post"            # prueba, NO publica
  python3 publicar.py videos/mi_video.mp4 "Texto del post" --confirmar  # publica de verdad
  Opciones: --audio=<audio_id> --audio-vol=<1-100> --video-vol=<1-100>  (canción del catálogo de Instagram)
            --solo-contenedor  (crea el contenedor y espera a que Instagram lo procese, sin publicar)

El video debe estar ya subido a la rama main de este repo, para que
GitHub Pages lo sirva en https://chacarlosgo-prog.github.io/bloxpick-web/videos/...
Variables de entorno: IG_ACCESS_TOKEN, IG_USER_ID.
"""
import json, os, sys, time, urllib.error, urllib.parse, urllib.request

API = "https://graph.facebook.com/v21.0"
BASE_URL = "https://chacarlosgo-prog.github.io/bloxpick-web/"


def llamar(metodo, ruta, **params):
    params["access_token"] = os.environ["IG_ACCESS_TOKEN"]
    datos = urllib.parse.urlencode(params)
    if metodo == "GET":
        req = urllib.request.Request(f"{API}/{ruta}?{datos}")
    else:
        req = urllib.request.Request(f"{API}/{ruta}", data=datos.encode(), method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Error de Instagram ({e.code}): {e.read().decode()[:500]}")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    opc = dict(a[2:].split("=", 1) for a in sys.argv[1:] if a.startswith("--") and "=" in a)
    solo_cont = "--solo-contenedor" in sys.argv
    confirmar = "--confirmar" in sys.argv or solo_cont
    if len(args) != 2:
        sys.exit(__doc__)
    ruta_video, texto = args
    url = ruta_video if ruta_video.startswith("http") else BASE_URL + ruta_video.lstrip("/")
    ig = os.environ["IG_USER_ID"]

    # 1. El video tiene que estar en línea y ser mp4
    # (Instagram descarga el video por su cuenta; si esta máquina no puede abrir
    #  github.io, solo se avisa y se sigue.)
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=30) as r:
            tipo, tam = r.headers.get("Content-Type"), int(r.headers.get("Content-Length", 0))
        print(f"Video OK: {url} ({tipo}, {tam/1e6:.1f} MB)")
    except urllib.error.HTTPError as e:
        sys.exit(f"El video no está en línea ({e.code}): {url}")
    except (urllib.error.URLError, OSError):
        print(f"Aviso: desde aquí no se pudo revisar {url}; Instagram lo descargará directo.")

    cuenta = llamar("GET", ig, fields="username,media_count")
    cupo = llamar("GET", f"{ig}/content_publishing_limit", fields="quota_usage,config")["data"][0]
    print(f"Cuenta: @{cuenta['username']} · posts: {cuenta['media_count']} · "
          f"cupo usado hoy: {cupo['quota_usage']}/{cupo['config']['quota_total']}")
    print(f"Texto:\n{texto}\n")

    if not confirmar:
        print("PRUEBA: no se publicó nada. Agrega --confirmar para publicar.")
        return

    # 2. Crear el contenedor del Reel y esperar a que Instagram procese el video
    extra = {}
    if "audio" in opc:
        conf = {"audio_id": opc["audio"]}
        if "audio-vol" in opc: conf["audio_volume"] = int(opc["audio-vol"])
        if "video-vol" in opc: conf["video_volume"] = int(opc["video-vol"])
        extra["audio_configuration"] = json.dumps(conf)
        print(f"Audio: {conf}")
    if "--ia" in sys.argv:
        extra["is_ai_generated"] = "true"
    cont = llamar("POST", f"{ig}/media", media_type="REELS", video_url=url,
                  caption=texto, share_to_feed="true", **extra)["id"]
    print(f"Contenedor {cont} creado, procesando...")
    for _ in range(60):
        estado = llamar("GET", cont, fields="status_code,status")
        if estado["status_code"] == "FINISHED":
            break
        if estado["status_code"] in ("ERROR", "EXPIRED"):
            sys.exit(f"Instagram rechazó el video: {estado}")
        time.sleep(10)
    else:
        sys.exit("Instagram tardó más de 10 minutos en procesar el video.")

    if solo_cont:
        print(f"CONTENEDOR LISTO ({cont}); no se publicó nada.")
        return

    # 3. Publicar
    post = llamar("POST", f"{ig}/media_publish", creation_id=cont)["id"]
    link = llamar("GET", post, fields="permalink").get("permalink")
    print(f"PUBLICADO: {link}")
    if "--ia" in sys.argv:
        ia = llamar("GET", post, fields="is_ai_generated").get("is_ai_generated")
        print("ETIQUETA IA: puesta por API" if ia else "ETIQUETA IA: NO quedó; ponerla desde Chrome con el Remote Control")


if __name__ == "__main__":
    main()
