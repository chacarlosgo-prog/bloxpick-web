// Pega aquí tus enlaces de afiliado, entre las comillas.
// Si uno queda vacío, sale el enlace normal, sin aviso de comisión.
// Higgsfield solo aparece cuando tiene enlace.
const AFILIADO = {
  elevenlabs: "https://try.elevenlabs.io/538lxzjff4lu",
  higgsfield: "https://higgsfield.ai/?fpr=lomyny",
  vidiq: "",
};

const enlaceAfiliado = id => { const u = (AFILIADO[id] || "").trim(); return u.startsWith("https://") ? u : ""; };
// ElevenLabs pide este texto a sus afiliados en cada página con su marca.
const MARCAS = () => enlaceAfiliado("elevenlabs") ? " ElevenLabs and the ElevenLabs logo are registered trademarks or trademarks of ElevenLabs, Inc. Used with permission. Bloxpick is not sponsored by, endorsed by, or affiliated with ElevenLabs, except as an independent participant in the Creator Affiliate Program." : "";
