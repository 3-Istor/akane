// The web fonts' stylesheet (index.html, id "webfonts") arrives as media="print" so it never delays the first
// paint; once loaded it is switched to every medium. Without it the device's fonts stay: the app works the same.
export function enableWebFonts(doc = globalThis.document) {
  const link = doc?.getElementById?.('webfonts')
  if (!link || link.media === 'all') return
  const on = () => {
    link.media = 'all'
  }
  // Already loaded (cached): `sheet` is set. Otherwise wait for it.
  if (link.sheet) on()
  else link.addEventListener('load', on, { once: true })
}
