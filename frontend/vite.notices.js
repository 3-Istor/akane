import { readFileSync } from 'node:fs'

// KanjiCanvas's MIT licence asks for its notice "in all copies or substantial portions" of the code, with a
// link to its repository. The minifier drops comments, so the notice is put back at the top of each built
// chunk that holds the vendored recogniser or its patterns, after minification.
const VENDOR = '/src/vendor/kanjicanvas/'

export function noticeComment(licence) {
  return `/*! KanjiCanvas (http://github.com/asdfjkl/kanjicanvas), vendored in src/vendor/kanjicanvas.\n${licence
    .replaceAll('*/', '* /')
    .trim()}\n*/\n`
}

export default function kanjiCanvasNotice() {
  const licence = readFileSync(new URL('./src/vendor/kanjicanvas/LICENSE.TXT', import.meta.url), 'utf8')
  return {
    name: 'akane-kanjicanvas-notice',
    apply: 'build',
    generateBundle(_options, bundle) {
      for (const chunk of Object.values(bundle)) {
        if (chunk.type !== 'chunk') continue
        if (!chunk.moduleIds.some((id) => id.replaceAll('\\', '/').includes(VENDOR))) continue
        chunk.code = noticeComment(licence) + chunk.code
      }
    },
  }
}
