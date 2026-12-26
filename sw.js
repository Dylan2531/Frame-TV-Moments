// Bewaart geen foto's of instellingen. Toont alleen uitleg als de NAS onbereikbaar is.
// Stores no photos or settings. Only explains when the NAS cannot be reached.
const nl=navigator.language.startsWith('nl')
const page=`<!doctype html><html lang="${nl?'nl':'en'}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Frame TV Moments</title>
<style>body{margin:0;min-height:100dvh;display:grid;place-content:center;justify-items:start;padding:8%;box-sizing:border-box;background:#f7f6f1;color:#213831;font:16px/1.6 system-ui}h1{font:32px/1.15 Georgia;letter-spacing:-1px;margin:0}p{max-width:34ch;color:#586b63}a{background:#234e42;color:white;border-radius:8px;padding:13px 20px;text-decoration:none}</style>
<h1>${nl?'De NAS is niet bereikbaar':'Cannot reach the NAS'}</h1>
<p>${nl?'Verbind je telefoon met de wifi thuis of je VPN en controleer of de NAS aanstaat.':'Connect your phone to your home Wi-Fi or VPN and check that the NAS is on.'}</p>
<a href="/">${nl?'Opnieuw proberen':'Try again'}</a></html>`
self.addEventListener('install',()=>self.skipWaiting())
self.addEventListener('activate',event=>event.waitUntil(self.clients.claim()))
self.addEventListener('fetch',event=>{
 if(event.request.mode!=='navigate')return
 event.respondWith(fetch(event.request).catch(()=>new Response(page,{status:503,headers:{'Content-Type':'text/html; charset=utf-8'}})))
})
