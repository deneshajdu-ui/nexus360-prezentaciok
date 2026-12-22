// Mért 3D séta-link: ingatlanprezi.nexus360.hu/s/<kód> → a Matterport-sétára irányít, közben rögzíti a megnyitást.
// A kódhoz tartozó séta címe az /sl/<kód>.txt fájlban van (1. sor: séta-link, 2. sor: megrendelésszám).
const MERES = 'https://nexus360hu.app.n8n.cloud/webhook/ip-meres';
export async function onRequest(ctx) {
  const { request, env, params } = ctx;
  const kod = String(params.kod || '').toLowerCase().replace(/[^a-z0-9-]/g, '').slice(0, 60);
  let cel = '', szam = '';
  if (kod) {
    const r = await env.ASSETS.fetch(new URL('/sl/' + kod + '.txt', request.url));
    if (r.ok) { const sorok = (await r.text()).split(/\r?\n/); cel = (sorok[0] || '').trim(); szam = (sorok[1] || '').trim(); }
  }
  if (!/^https:\/\/(my\.)?matterport\.com\//.test(cel)) {
    return new Response('A séta nem található.', { status: 404, headers: { 'content-type': 'text/plain; charset=utf-8' } });
  }
  if (request.method === 'GET' && szam) {
    const ua = request.headers.get('user-agent') || '';
    let forras = 'kozvetlen';
    try { const ref = request.headers.get('referer'); if (ref) forras = new URL(ref).hostname; } catch (e) {}
    const u = new URL(request.url);
    forras = u.searchParams.get('utm_source') || forras;
    const eszkoz = /mobi|android|iphone/i.test(ua) ? 'mobil' : 'asztali';
    ctx.waitUntil(fetch(MERES, { method: 'POST', headers: { 'content-type': 'text/plain', 'user-agent': ua }, body: JSON.stringify({ esemeny: 'seta_link', oldal: szam, eszkoz, forras }) }).catch(() => {}));
  }
  return new Response(null, { status: 302, headers: { location: cel, 'cache-control': 'no-store', 'x-robots-tag': 'noindex' } });
}
