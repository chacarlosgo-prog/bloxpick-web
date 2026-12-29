const ES = document.documentElement.lang === "es";
const T = ES ? {copiado: "Copiado", elige: "Seleccionado. Ahora cópialo", falla: "No se pudo copiar. Usa el enlace para descargar"}
             : {copiado: "Copied", elige: "Selected. Now copy it", falla: "Couldn't copy. Use the download link"};

// Enlaces de afiliado: el aviso sale pegado al enlace, antes de tocarlo.
const NOMBRE = {elevenlabs: "ElevenLabs", higgsfield: "Higgsfield"};
for (const a of document.querySelectorAll("[data-af]")) {
  const id = a.dataset.af, url = enlaceAfiliado(id);
  if (!url) continue;
  a.href = url; a.rel = "sponsored";
  const p = document.createElement("p"); p.className = "comision";
  p.textContent = ES ? `Publicidad. Soy afiliado independiente de ${NOMBRE[id]} y puedo ganar una comisión si te suscribes con este enlace.`
                     : `Ad. I'm an independent affiliate of ${NOMBRE[id]} and I may earn a commission if you subscribe through this link.`;
  a.parentElement.before(p);
  const caja = a.closest("[data-solo]"); if (caja) caja.hidden = false;
}
for (const m of document.querySelectorAll(".marcas")) m.textContent = MARCAS();

async function copiar(boton, leer, elegir) {
  const antes = boton.dataset.texto ??= boton.textContent;
  try { await navigator.clipboard.writeText(await leer()); boton.textContent = T.copiado; }
  catch { boton.textContent = elegir(); }
  setTimeout(() => boton.textContent = antes, 2500);
}
for (const b of document.querySelectorAll("[data-copiar]")) {
  const t = document.getElementById(b.dataset.copiar);
  b.addEventListener("click", () => copiar(b, () => t.textContent, () => { getSelection().selectAllChildren(t); return T.elige; }));
}
for (const b of document.querySelectorAll("[data-archivo]")) {
  const guion = fetch(b.dataset.archivo).then(r => { if (!r.ok) throw new Error(r.status); return r.text(); }); guion.catch(() => {});
  b.addEventListener("click", () => copiar(b, () => guion, () => T.falla));
}
// Solo en celulares que pueden compartir.
for (const b of document.querySelectorAll("[data-enviar]")) {
  if (!navigator.share || !matchMedia("(pointer: coarse)").matches) continue;
  b.hidden = false;
  b.addEventListener("click", () => navigator.share({title: document.title, url: location.href}).catch(() => {}));
}

// Marca en el índice el paso que se está leyendo.
const pasos = [...document.querySelectorAll(".idx a")];
const vista = new IntersectionObserver(es => { for (const e of es) if (e.isIntersecting) for (const a of pasos) a.classList.toggle("on", a.hash === "#" + e.target.id); }, {rootMargin: "-20% 0px -70%"});
for (const s of document.querySelectorAll("main section[id]")) vista.observe(s);
// Quien pide menos movimiento ve los clips quietos.
if (matchMedia("(prefers-reduced-motion: reduce)").matches) for (const v of document.querySelectorAll("video")) { v.autoplay = false; v.pause(); }
