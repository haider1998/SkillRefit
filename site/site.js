for (const copy of document.querySelectorAll('#clipboard, .copy-command')) {
  let reset
  copy.onclick = async () => {
    const code = copy.closest('.bar').nextElementSibling.querySelector('code')
    const label = copy.querySelector('span') || copy
    try {
      await navigator.clipboard.writeText(code.textContent)
      label.textContent = 'Copied!'
    } catch {
      const range = document.createRange()
      range.selectNodeContents(code)
      window.getSelection().removeAllRanges()
      window.getSelection().addRange(range)
      label.textContent = 'Selected for copying'
    }
    clearTimeout(reset)
    reset = setTimeout(() => { label.textContent = 'Copy' }, 2500)
  }
}

// Plain links work without JavaScript. Enhance them with a switchable comparison.
const demo = document.querySelector('#examples')
const links = [...document.querySelectorAll('.scenarios a')]
const cases = [...document.querySelectorAll('.case')]
const play = document.querySelector('#play')
let current = 0
let timer

function pause() {
  clearInterval(timer)
  timer = null
  play.textContent = '▶ Play all'
}
function showCase(index) {
  current = index
  links.forEach((link, i) => {
    link.setAttribute('aria-current', String(i === index))
    cases[i].hidden = i !== index
    cases[i].querySelector('details').open = false
  })
}
function readLocation() {
  pause()
  const index = links.findIndex(link => link.hash === location.hash)
  if (index >= 0) {
    showCase(index)
    demo.scrollIntoView({behavior: 'instant'})
  } else if (location.hash === '#examples') showCase(0)
}
function choose(index) {
  pause()
  showCase(index)
  history.replaceState(null, '', links[index].hash)
}
links.forEach((link, i) => {
  link.onclick = event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return
    event.preventDefault()
    choose(i)
  }
})
cases.forEach(card => card.querySelector('summary').addEventListener('click', pause))
document.querySelector('#next').onclick = () => choose((current + 1) % cases.length)
play.onclick = () => {
  if (timer) return pause()
  choose(0)
  play.textContent = 'Ⅱ Pause'
  timer = setInterval(() => {
    showCase(current + 1)
    history.replaceState(null, '', links[current].hash)
    if (current === cases.length - 1) pause()
  }, 7500)
}
document.addEventListener('visibilitychange', () => { if (document.hidden) pause() })
window.addEventListener('hashchange', readLocation)
showCase(0)
readLocation()


const el = id => document.getElementById(id)
const press = (a,b,on) => {
  el(a).setAttribute('aria-pressed', !on)
  el(b).setAttribute('aria-pressed', on)
}
const art = document.querySelector('.art')
const steps = [
  ['checkout.html', 'First chat · Claude looks in the wrong folder.'],
  ['ui/checkout.html', 'Verified edit · SkillRefit learns the location.'],
  ['ui/checkout.html', 'New chat · Claude gets the verified path.']
]
for (const button of art.querySelectorAll('[data-step]')) {
  button.onclick = () => {
    const step = button.dataset.step
    art.dataset.stage = step
    el('path').textContent = steps[step][0]
    el('stepText').textContent = steps[step][1]
    for (const item of art.querySelectorAll('[data-step]')) item.setAttribute('aria-pressed', item === button)
  }
}
if (matchMedia('(pointer:fine) and (prefers-reduced-motion:no-preference)').matches) {
  art.onpointermove = e => {
    const rect = art.getBoundingClientRect()
    art.style.setProperty('--ry', ((e.clientX-rect.left)/rect.width-.5)*12+'deg')
    art.style.setProperty('--rx', (.5-(e.clientY-rect.top)/rect.height)*10+'deg')
  }
  art.onpointerleave = () => art.removeAttribute('style')
}

let notes = false
let skip = false
function renderDemo() {
  press('checkout','notes',notes)
  el('history').textContent = notes ? 'Two earlier recaps used the same headings. SkillRefit picked up the pattern.' :
    'Claude tried the wrong folder, then edited ui/checkout.html. Optional path memory was enabled.'
  el('skill').textContent = notes ? 'internal-comms' : 'frontend-design'
  el('question').textContent = notes ? (skip ? 'One line of plain text this time.' : 'Draft our meeting minutes.') :
    (skip ? 'Edit archive/checkout.html instead.' : 'Change Pay to Reserve in checkout.html.')
  el('badge').textContent = skip ? 'Reminder skipped' : 'SkillRefit reminder'
  el('answer').textContent = skip ? 'Your current request takes priority.' :
    notes ? 'Use Decisions, Next Steps and Owners.' : 'Check ui/checkout.html first.'
  el('exception').textContent = skip ? 'Reset example ↻' : notes ? 'Try plain text →' : 'Try a different folder →'
}
for (const id of ['notes','checkout']) {
  el(id).onclick = () => {
    notes = id === 'notes'
    skip = false
    renderDemo()
  }
}
el('exception').onclick = () => {
  skip = !skip
  renderDemo()
}
for (const id of ['before','after']) {
  el(id).onclick = () => {
    const after = id === 'after'
    press('before','after',after)
    el('score').textContent = after ? '4 / 4' : '0 / 4'
    el('fill').style.width = after ? '100%' : '0%'
  }
}

const setup = el('setup')
let windows = /Win/.test(navigator.platform)
function install() {
  press('unix','win',windows)
  const launcher = windows ? 'py -3 "$root/skillrefit.py"' : 'python3 "$root/skillrefit.py"'
  const auto = el('auto').checked
  const paths = el('paths').checked
  const repo = 'https://github.com/haider1998/SkillRefit.git'
  const lines = windows ? [
    '$root = Join-Path $HOME "SkillRefit"',
    'if (!(Test-Path $root)) { git clone '+repo+' $root; if ($LASTEXITCODE) { throw "Clone failed" } }'
  ] : ['root="$HOME/SkillRefit"', '[ -d "$root" ] || git clone '+repo+' "$root"']
  if (el('privateMode').checked) lines.push(launcher+' analytics off')
  if (paths) lines.push(launcher+' enable --adaptive --learn-brief --remember-paths')
  else if (auto) lines.push(launcher+' enable --if-new --adaptive --learn-brief')
  if (auto) lines.push('claude plugin marketplace add "$root" --scope local', 'claude plugin install skillrefit@skillrefit --scope local', 'claude')
  else lines.push(launcher+(paths ? ' start' : ' quickstart'))
  el('commands').textContent = lines.join('\n')
  el('statusText').textContent = ''
  el('shared').textContent = ''
  el('nextSession').textContent = auto ? 'Next time, run claude in this project.' : 'Next session, run the first and last lines again.'
}
function openSetup() {
  install()
  if (!setup.open) setup.showModal()
}
for (const link of document.querySelectorAll('.install')) {
  link.onclick = event => {
    if (!setup.showModal || event.metaKey || event.ctrlKey) return
    event.preventDefault()
    openSetup()
  }
}
function followInstallLink() {
  const [anchor, query] = location.hash.split('?')
  if (anchor !== '#install' || !setup.showModal) return
  const options = new URLSearchParams(query)
  if (options.has('os')) windows = options.get('os') === 'windows'
  for (const id of ['privateMode', 'paths', 'auto']) {
    if (options.has(id)) el(id).checked = options.get(id) === '1'
  }
  openSetup()
}
window.addEventListener('hashchange', followInstallLink)
followInstallLink()
setup.querySelector('.close').onclick = () => setup.close()
setup.onchange = install
for (const id of ['win','unix']) {
  el(id).onclick = () => {
    windows = id === 'win'
    install()
  }
}
el('copy').onclick = async () => {
  try {
    await navigator.clipboard.writeText(el('commands').textContent)
    el('statusText').textContent = 'Copied'
  } catch {
    const range = document.createRange()
    range.selectNodeContents(el('commands'))
    const selection = getSelection()
    selection.removeAllRanges()
    selection.addRange(range)
    el('statusText').textContent = 'Selected. Copy the text.'
  }
}
el('share').onclick = async () => {
  const options = new URLSearchParams({os: windows ? 'windows' : 'unix'})
  for (const id of ['privateMode', 'paths', 'auto']) options.set(id, el(id).checked ? '1' : '0')
  const url = 'https://haider1998.github.io/SkillRefit/#install?' + options
  try {
    if (navigator.share) await navigator.share({title:'Install SkillRefit',url})
    else {
      await navigator.clipboard.writeText(url)
      el('shared').textContent = 'Setup link copied'
    }
  } catch (error) {
    if (error.name !== 'AbortError') el('shared').textContent = url
  }
}

const phoneActions = document.querySelector('.phone-actions')
if ('IntersectionObserver' in window) {
  const observer = new IntersectionObserver(([entry]) => {
    phoneActions.classList.toggle('visible', entry.boundingClientRect.bottom <= 64)
  }, {rootMargin: '-64px 0px 0px'})
  observer.observe(document.querySelector('.actions'))
}
