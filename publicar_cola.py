#!/usr/bin/env python3
"""Publica la entrada de cola_historias.json cuya fecha es FECHA (o hoy, hora de México)."""
import json, subprocess, sys, datetime, zoneinfo
fecha = sys.argv[1] if len(sys.argv) > 1 else datetime.datetime.now(zoneinfo.ZoneInfo("America/Mexico_City")).date().isoformat()
RAW = "https://raw.githubusercontent.com/chacarlosgo-prog/bloxpick-web/claude/project-thread-od1q2o/videos/historias/"
for e in json.load(open("cola_historias.json")):
    if e["fecha"] == fecha:
        sys.exit(subprocess.call(["python3", "publicar.py", RAW + e["video"] + ".mp4", e["texto"],
            f"--audio={e['audio']}", f"--audio-vol={e['vol']}", "--confirmar"]+(["--ia"] if e.get("ia",True) else [])))
sys.exit(f"Nada en la cola para {fecha}")
