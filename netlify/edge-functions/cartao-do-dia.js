// Troca a prévia do link (WhatsApp, Telegram etc.) pela do Evangelho do dia.
// Os robôs de prévia não rodam JavaScript, então o ajuste é feito aqui, antes de a página sair.
// Data: ?d=AAAA-MM-DD no link (o botão Compartilhar já põe) ou o dia de hoje em Brasília.

const esc = s => String(s).replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;");

function trocarMeta(html, atributo, nome, valor) {
  const re = new RegExp(`(<meta ${atributo}="${nome}" content=")[^"]*(")`);
  return html.replace(re, `$1${esc(valor)}$2`);
}

export default async (request, context) => {
  const resposta = await context.next();
  if (!(resposta.headers.get("content-type") || "").includes("text/html")) return resposta;
  const original = await resposta.text();
  try {
    const url = new URL(request.url);
    const hoje = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Sao_Paulo" }).format(new Date());
    const pedido = url.searchParams.get("d") || "";
    const data = /^\d{4}-\d{2}-\d{2}$/.test(pedido) ? pedido : hoje;
    const dias = await (await fetch(new URL("/og/dias.json", url))).json();
    const info = dias[data];
    if (!info) throw new Error("sem cartão para " + data);
    let html = original;
    const titulo = `Evangelho de hoje: ${info.ref} — ${info.tema}`;
    let h = 5381;
    for (const c of info.ref + info.tema + info.chamariz) h = ((h * 33) ^ c.charCodeAt(0)) >>> 0;
    const imagem = `${url.origin}/og/${data}.jpg?v=${h.toString(36).slice(0, 5)}`;
    const link = url.href;
    html = trocarMeta(html, "property", "og:title", titulo);
    html = trocarMeta(html, "property", "og:description", info.chamariz);
    html = trocarMeta(html, "property", "og:image", imagem);
    html = trocarMeta(html, "property", "og:image:alt", `${titulo}. ${info.chamariz}`);
    html = trocarMeta(html, "property", "og:url", link);
    const cabecalhos = new Headers(resposta.headers);
    cabecalhos.delete("content-length");
    return new Response(html, { status: resposta.status, headers: cabecalhos });
  } catch (e) {
    const cabecalhos = new Headers(resposta.headers);
    cabecalhos.delete("content-length");
    return new Response(original, { status: resposta.status, headers: cabecalhos });
  }
};

export const config = { path: ["/", "/index.html"] };
