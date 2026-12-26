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
    el('buttonLabel').textContent = ['Pay', 'Reserve', 'Continue'][step]
    el('locationLabel').textContent = step === '0' ? './' : 'ui/'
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

const panels = [...document.querySelectorAll('.replay')]
const choices = [...document.querySelectorAll('.choices button')]
const examples = {
  checkout: ['Same skill', 'Different folder', 'Different skill'],
  notes: ['Meeting minutes', 'Plain text', 'New topic']
}
let example = 'checkout'
let selected = 0

function showReplay(name, index, userAction = false) {
  example = name
  selected = index
  press('checkout', 'notes', name === 'notes')
  choices.forEach((button, i) => {
    button.textContent = examples[name][i]
    button.setAttribute('aria-pressed', index === i)
  })
  for (const panel of panels) {
    panel.hidden = panel.dataset.example !== name || Number(panel.dataset.case) !== index
  }
  if (userAction && matchMedia('(max-width:820px)').matches) {
    const result = document.querySelector('.replay:not([hidden]) .response')
    if (result.getBoundingClientRect().bottom > window.innerHeight - 80) {
      el('demo').scrollIntoView({block: 'start', behavior: 'instant'})
    }
  }
  el('demoStatus').textContent = ''
  el('tryExample').textContent = name === 'checkout' ? 'Try the checkout fix ↗' : 'Try a meeting recap ↗'
}

function readReplay() {
  const match = location.hash.match(/^#demo\?(checkout|notes)=(0|1|2)$/)
  if (match) {
    showReplay(match[1], Number(match[2]))
    el('demo').scrollIntoView({behavior: 'instant'})
  }
}
for (const name of Object.keys(examples)) el(name).onclick = () => showReplay(name, 0, true)
choices.forEach((button, i) => {
  button.onclick = () => showReplay(example, i, true)
})
showReplay(example, selected)
readReplay()
window.addEventListener('hashchange', readReplay)

const siteUrl = 'https://haider1998.github.io/SkillRefit/'
async function shareLink(url, title, status) {
  try {
    if (navigator.share) await navigator.share({title, url})
    else {
      await navigator.clipboard.writeText(url)
      el(status).textContent = 'Link copied'
    }
  } catch (error) {
    if (error.name !== 'AbortError') el(status).textContent = url
  }
}
el('shareExample').onclick = () => shareLink(siteUrl+'#demo?'+example+'='+selected, 'Try SkillRefit', 'demoStatus')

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
let task = 'notes'
const firstPrompts = {
  notes: 'From now on, for meeting recaps use headings Decisions, Next Steps and Owners. Draft a recap. We chose blue. Maya will order fabric by Friday.',
  checkout: 'Use the frontend-design skill. Change the checkout button from Pay to Reserve in checkout.html.'
}
function install() {
  press('unix','win',windows)
  const auto = el('auto').checked
  el('pathNotice').hidden = !el('paths').checked && task !== 'checkout'
  el('promptStatus').textContent = ''
  const file = task === 'checkout'
  setup.querySelector('.first-task summary').textContent = file ? 'Try a checkout edit' : 'Try a meeting recap'
  el('firstTask').textContent = file
    ? 'Use a test project with the frontend-design skill and a checkout.html file in a subfolder. Enable path memory above. If Claude misses the file and then edits it, try another edit in a fresh chat.'
    : 'Copy the sample prompt. If the reply uses the three headings, start a fresh chat and ask for meeting minutes. Use the status command to check what SkillRefit learned.'
  const paths = el('paths').checked
  const repo = 'https://github.com/haider1998/SkillRefit.git'
  const root = windows ? '"$HOME/SkillRefit"' : '~/SkillRefit'
  const launcher = windows ? 'py -3 "$HOME/SkillRefit/skillrefit.py"' : 'python3 ~/SkillRefit/skillrefit.py'
  const clone = 'git clone '+repo+' '+root
  const lines = [windows ? 'if (!(Test-Path '+root+')) { '+clone+' }' : '[ -d '+root+' ] || '+clone]
  if (el('privateMode').checked) lines.push(launcher+' analytics off')
  if (paths) lines.push(launcher+' enable --adaptive --learn-brief --remember-paths')
  else if (auto) lines.push(launcher+' enable --if-new --adaptive --learn-brief')
  if (auto) {
    lines.push('claude plugin marketplace add '+root+' --scope local',
               'claude plugin install skillrefit@skillrefit --scope local', 'claude')
  } else {
    lines.push(launcher+(paths ? ' start' : ' quickstart'))
  }
  el('commands').textContent = lines.join('\n')
  el('statusText').textContent = ''
  el('shared').textContent = ''
  el('nextSession').textContent = auto ? 'Next time, run claude here.' : 'Next time, run just the last line.'
}
function openSetup() {
  install()
  if (!setup.open) setup.showModal()
}
for (const link of document.querySelectorAll('.install')) {
  link.onclick = event => {
    if (!setup.showModal || event.metaKey || event.ctrlKey) return
    event.preventDefault()
    task = link.id === 'tryExample' ? example : 'notes'
    setup.querySelector('.first-task').open = link.id === 'tryExample'
    openSetup()
  }
}
function followInstallLink() {
  const [anchor, query] = location.hash.split('?')
  if (anchor !== '#install' || !setup.showModal) return
  const options = new URLSearchParams(query)
  task = options.get('example') === 'checkout' ? 'checkout' : 'notes'
  setup.querySelector('.first-task').open = options.has('example')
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
el('copyPrompt').onclick = async () => {
  try {
    await navigator.clipboard.writeText(firstPrompts[task])
    el('promptStatus').textContent = 'Copied'
  } catch {
    el('promptStatus').textContent = firstPrompts[task]
  }
}
el('share').onclick = () => {
  const options = new URLSearchParams({os: windows ? 'windows' : 'unix'})
  if (setup.querySelector('.first-task').open) options.set('example', task)
  for (const id of ['privateMode', 'paths', 'auto']) options.set(id, el(id).checked ? '1' : '0')
  shareLink(siteUrl+'#install?'+options, 'Install SkillRefit', 'shared')
}

const phoneActions = document.querySelector('.phone-actions')
if ('IntersectionObserver' in window) {
  const observer = new IntersectionObserver(([entry]) => {
    phoneActions.classList.toggle('visible', entry.boundingClientRect.bottom <= 64)
  }, {rootMargin: '-64px 0px 0px'})
  observer.observe(document.querySelector('.actions'))
}

const watch = document.querySelector('.watch')
const film = el('film')
const video = film.querySelector('video')
watch.onclick = event => {
  if (!film.showModal || event.metaKey || event.ctrlKey || event.shiftKey) return
  event.preventDefault()
  film.showModal()
  if (!video.src) video.src = watch.href
  video.play().catch(() => video.focus())
}
film.querySelector('.close').onclick = () => film.close()
film.querySelector('a[href="#demo"]').onclick = () => film.close()
film.onclose = () => {
  video.pause()
  if (video.readyState) video.currentTime = 0
}
