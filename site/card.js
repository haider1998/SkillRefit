// The visitor's own rule as a picture to share. Made in the browser, sent nowhere.
{
const card = document.querySelector('#card'), sheet = card.querySelector('canvas'), note = card.querySelector('[role=status]')
const form = card.querySelector('form'), input = form.querySelector('input'), page = 'https://haider1998.github.io/SkillRefit/'
const W = 1600, H = 900, EDGE = 100
let rule = 'From now on, start in Figma.', ready = false

function paint() {
  const x = sheet.getContext('2d')
  const face = (size, weight) => {
    x.font = `${weight} ${size}px Geist, Arial, sans-serif`
    x.letterSpacing = `${-size * .045}px`
  }
  const text = (words, left, top, size, weight, colour) => {
    face(size, weight)
    x.fillStyle = colour
    x.fillText(words, left, top)
  }
  x.fillStyle = '#0d2a1e'
  x.fillRect(0, 0, W, H)
  text('What I keep telling Claude', EDGE, 156, 44, 500, '#b3c9bc')
  // The largest size at which the rule fits in three lines.
  let size = 172, lines
  for (; size > 60; size -= 4) {
    face(size, 600)
    lines = ['']
    for (const word of rule.split(' ')) {
      const longer = `${lines.at(-1)} ${word}`.trim()
      if (x.measureText(longer).width <= W - EDGE * 2) lines[lines.length - 1] = longer
      else lines.push(word)
    }
    if (lines.length <= 3 && lines.every(line => x.measureText(line).width <= W - EDGE * 2)) break
  }
  const first = 470 - (lines.length - 1) * size * .51 + size * .34
  lines.forEach((line, i) => text(line, EDGE - size * .05, first + i * size * 1.02, size, 600, '#c5f56f'))
  x.save()
  x.translate(EDGE, 768)
  x.scale(1.15, 1.15)
  x.fillStyle = '#c5f56f'
  for (const y of [0, 11, 22]) { x.save(); x.translate(0, y); x.fill(new Path2D('M1 12 20 1l19 11-6 3.5-13-7.4-13 7.4Z')); x.restore() }
  x.restore()
  text('SkillRefit', EDGE + 64, 808, 44, 600, '#fff')
  x.textAlign = 'right'
  text('What do you keep telling yours?', W - EDGE, 808, 36, 500, '#b3c9bc')
  x.textAlign = 'left'
}
addEventListener('rule', event => {
  rule = event.detail
  sheet.setAttribute('aria-label', `A card that says: What I keep telling Claude. ${rule}`)
  if (ready) paint()
})
// The same check as the box at the top, so both always agree.
form.onsubmit = event => {
  event.preventDefault()
  if (!input.value.trim()) return input.focus()
  document.querySelector('#say').value = input.value
  document.querySelector('#keep').requestSubmit()
  note.textContent = judgeRule(tidyRule(input.value)) === 'kept' ? 'Your card is ready.' : document.querySelector('#said').textContent
}
const picture = () => new Promise((done, fail) => sheet.toBlob(blob => blob ? done(blob) : fail(new Error('No picture')), 'image/png'))
const save = async () => {
  const link = document.createElement('a')
  link.href = URL.createObjectURL(await picture())
  link.download = 'what-i-keep-telling-claude.png'
  link.click()
  setTimeout(() => URL.revokeObjectURL(link.href), 4000)
  note.textContent = 'Saved as a picture.'
}
const [share, copy, keep] = ['share', 'copy', 'save'].map(name => card.querySelector(`[data-card=${name}]`))
const trial = typeof File === 'function' && new File([''], 'card.png', {type: 'image/png'})
share.hidden = !(trial && navigator.canShare?.({files: [trial]}))
copy.hidden = typeof ClipboardItem !== 'function'
share.onclick = async () => {
  try {
    const file = new File([await picture()], 'what-i-keep-telling-claude.png', {type: 'image/png'})
    await navigator.share({files: [file], text: `What do you keep telling Claude? ${page}`})
  } catch (error) { if (error.name !== 'AbortError') save() }
}
copy.onclick = async () => {
  try {
    await navigator.clipboard.write([new ClipboardItem({'image/png': picture()})])
    note.textContent = 'Copied. Paste it into a post or a chat.'
  } catch { save() }
}
keep.onclick = save
Promise.all([500, 600].map(weight => document.fonts?.load(`${weight} 40px Geist`))).catch(() => {}).then(() => { ready = true; paint() })
}
