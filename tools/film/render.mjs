// Draw film.html frame by frame in headless Chrome. node render.mjs OUT_DIR [tall] [--at 1.5,9,...] [--only 11-29]
// Needs Node 22+ and Chrome (set CHROME to its path if it is not found). Nothing is downloaded.
import {spawn} from 'node:child_process'
import {mkdirSync, mkdtempSync, rmSync, writeFileSync} from 'node:fs'
import {tmpdir} from 'node:os'
import {join} from 'node:path'
import {fileURLToPath} from 'node:url'

const [out, ...flags] = process.argv.slice(2)
const tall = flags.includes('tall'), at = flags.includes('--at') && flags[flags.indexOf('--at') + 1].split(',').map(Number)
const [width, height] = tall ? [1080, 1920] : [1920, 1080], FPS = 60, WORKERS = 4
const chrome = process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
const page = new URL('film.html', import.meta.url).href + (tall ? '?tall' : '')
mkdirSync(out, {recursive: true})

async function open() {
  const home = mkdtempSync(join(tmpdir(), 'film-'))
  const app = spawn(chrome, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${home}`, '--allow-file-access-from-files',
    '--hide-scrollbars', '--force-device-scale-factor=1', '--no-first-run', `--window-size=${width},${height}`, 'about:blank'], {stdio: ['ignore', 'ignore', 'pipe']})
  const port = await new Promise(done => app.stderr.on('data', d => { const m = /127\.0\.0\.1:(\d+)/.exec(d); if (m) done(m[1]) }))
  const target = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(x => x.type === 'page')
  const ws = new WebSocket(target.webSocketDebuggerUrl)
  await new Promise(done => ws.onopen = done)
  let id = 0
  const waiting = new Map()
  ws.onmessage = ({data}) => { const m = JSON.parse(data); waiting.get(m.id)?.(m.result); waiting.delete(m.id) }
  const send = (method, params = {}) => new Promise(done => { waiting.set(++id, done); ws.send(JSON.stringify({id, method, params})) })
  const run = async expression => {
    const r = await send('Runtime.evaluate', {expression, awaitPromise: true, returnByValue: true})
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text)
    return r.result.value
  }
  await send('Emulation.setDeviceMetricsOverride', {width, height, deviceScaleFactor: 1, mobile: false})
  await send('Page.navigate', {url: page})
  while (!await run('document.readyState === "complete" && typeof draw === "function"')) await new Promise(r => setTimeout(r, 50))
  await run('document.fonts.load("600 40px Geist").then(() => Promise.all([...document.images].map(i => i.decode()))).then(() => 1)')
  return {run, shot: async file => writeFileSync(file, Buffer.from((await send('Page.captureScreenshot', {format: 'jpeg', quality: 96})).data, 'base64')),
    close: () => new Promise(done => { app.on('exit', () => { rmSync(home, {recursive: true, force: true, maxRetries: 5}); done() }); ws.close(); app.kill() })}
}
const first = await open()
const {cues, duration, at: parts} = await first.run('({cues, duration: DURATION, at: T})')
writeFileSync(join(out, 'cues.json'), JSON.stringify({duration, at: parts, cues: cues.sort((a, b) => a.t - b.t)}))
const only = flags.includes('--only') && flags[flags.indexOf('--only') + 1].split('-').map(Number)   // redraw a few seconds of a finished render
const times = at || Array.from({length: duration * FPS}, (_, i) => i / FPS)
let next = only ? only[0] * FPS : 0
const end = only ? only[1] * FPS : times.length
const pages = [first, ...await Promise.all(Array.from({length: Math.min(WORKERS, times.length) - 1}, open))]
await Promise.all(pages.map(async p => {
  for (let i; (i = next++) < end;) {
    await p.run(`draw(${times[i]})`)
    await p.shot(join(out, `${String(i).padStart(5, '0')}.jpg`))
  }
  await p.close()
}))
console.log(`${times.length} frames in ${out}`)
process.exit(0)   // Chrome helpers can hold the pipe open for minutes
