// Mért értékelés-link: ingatlanprezi.nexus360.hu/e/<kód>?l=1|2 → a NEXUS360 Google-cégprofil értékelési oldalára irányít, közben rögzíti a kattintást.
const ERTEKELES = 'https://g.page/r/CVyuvYjHJP5gEBM/review';
const NAPLO = 'https://nexus360hu.app.n8n.cloud/webhook/ip-ertekeles';
export async function onRequest(ctx) {
  const { request, params } = ctx;
  const kod = String(params.kod || '').replace(/[^A-Za-z0-9]/g, '').slice(0, 64);
  if (request.method === 'GET' && kod) {
    const u = new URL(request.url);
    const l = u.searchParams.get('l') || '';
    const ua = request.headers.get('user-agent') || '';
    ctx.waitUntil(fetch(NAPLO, { method: 'POST', headers: { 'content-type': 'application/json', 'user-agent': ua }, body: JSON.stringify({ kod, l }) }).catch(() => {}));
  }
  return new Response(null, { status: 302, headers: { location: ERTEKELES, 'cache-control': 'no-store', 'x-robots-tag': 'noindex' } });
}
