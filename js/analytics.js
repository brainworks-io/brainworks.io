(() => {
  const origin = ''; // Set to your HTTPS Funnel origin, without a trailing slash.
  if (!/^https:\/\/[a-z0-9.-]+\.ts\.net$/.test(origin) || navigator.doNotTrack === '1' || navigator.globalPrivacyControl) return;
  const device = /iPad|Tablet/i.test(navigator.userAgent) ? 'Tablet' : /Mobile|Android/i.test(navigator.userAgent) ? 'Mobile' : 'Desktop';
  let region = 'Unknown', source = 'direct', action = 'view';
  try { region = new Intl.Locale(navigator.language).region || region; } catch {}
  if (!/^[A-Z]{2}$/.test(region)) region = 'Unknown';
  try {
    const host = new URL(document.referrer).hostname;
    if (/^[a-z0-9.-]{1,100}$/.test(host)) source = host;
  } catch {}
  try {
    if (!sessionStorage.getItem('bw-visit')) {
      sessionStorage.setItem('bw-visit', '1');
      action = 'visit';
    }
  } catch {}
  function send(action) {
    fetch(origin + '/event', {
      method: 'POST', mode: 'no-cors', credentials: 'omit', keepalive: true,
      referrerPolicy: 'origin', body: JSON.stringify({action, source, device, region})
    }).catch(() => {});
  }
  send(action);
  document.addEventListener('click', event => {
    const link = event.target.closest('a');
    if (link?.protocol === 'mailto:') send('email');
    if (link?.protocol === 'tel:') send('phone');
  }, true);
})();
