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
  if (index >= 0 || location.hash === '#examples' || location.hash === '#how') {
    demo.open = true
    showCase(Math.max(index, 0))
    demo.scrollIntoView({behavior: 'instant'})
  } else if (location.hash === '#offline') {
    const offline = document.querySelector('#offline')
    offline.open = true
    offline.scrollIntoView({behavior: 'instant'})
  }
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
demo.addEventListener('toggle', () => { if (!demo.open) pause() })
document.addEventListener('visibilitychange', () => { if (document.hidden) pause() })
window.addEventListener('hashchange', readLocation)
showCase(0)
readLocation()


const el = id => document.getElementById(id)
const press = (a,b,on) => {
  el(a).setAttribute('aria-pressed', !on)
  el(b).setAttribute('aria-pressed', on)
}
const panels = [...document.querySelectorAll('.replay')]
const choices = [...document.querySelectorAll('.choices button')]
const examples = {
  figma: ['Same skill', 'Skip Figma', 'Different skill'],
  proxy: ['External API', 'Explicit override', 'Internal service'],
  design: ['Same skill', 'Explicit override', 'Different skill'],
  tests: ['Run tests', 'Explicit npm', 'Unrelated task'],
  checkout: ['Same skill', 'Different folder', 'Different skill'],
  notes: ['Meeting minutes', 'Plain text', 'New topic']
}
let example = 'figma'
let selected = 0

function showReplay(name, index, userAction = false) {
  example = name
  selected = index
  for (const key of Object.keys(examples)) el(key).setAttribute('aria-pressed', key === name)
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
  el('tryExample').textContent = ({figma: 'Try Figma first ↗', proxy: 'Try proxy recall ↗', design: 'Try UI conventions ↗', tests: 'Try test recovery ↗', checkout: 'Try file recovery ↗', notes: 'Try a meeting recap ↗'})[name]
}

function readReplay() {
  const match = location.hash.match(/^#demo\?(figma|proxy|design|tests|checkout|notes)=(0|1|2)$/)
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
    el('resultNote').textContent = after
      ? 'Both had the right context after the note read.'
      : 'After the note read, both reached 4 / 4.'
    el('score').textContent = after ? '4 / 4' : '0 / 4'
    el('fill').style.width = after ? '100%' : '0%'
  }
}

const setup = el('setup')
const device = detectDevice(navigator)
let windows = device === 'windows'
let task = 'notes'
const firstPrompts = {
  figma: 'Use frontend-design to build a checkout page.',
  proxy: 'Call another external API.',
  design: 'Use the frontend-design skill. For checkout screens use BrandButton instead of Button. Update the payment screen.',
  tests: 'Check the latest fix and run the tests.',
  notes: 'From now on, for meeting recaps use headings Decisions, Next Steps and Owners. Draft a recap. We chose blue. Maya will order fabric by Friday.',
  checkout: 'Use the frontend-design skill. Change the checkout button from Pay to Reserve in checkout.html.'
}
function install() {
  press('unix','win',windows)
  const auto = el('auto').checked
  el('pathNotice').hidden = !el('paths').checked && task !== 'checkout'
  el('promptStatus').textContent = ''
  const taskInstructions = {
    figma: ['Try Figma first', 'Run these commands in two trusted projects. In the first, use the sample prompt, then say “From now on, start in Figma before coding.” In the second, use frontend-design to build a pricing page.'],
    proxy: ['Try proxy recall', 'Use a trusted project with an existing proxy recovery in the same profile. Ask about an approved external API. Follow your network policy and never trigger a failure deliberately.'],
    design: ['Try a UI convention', 'In a test project with frontend-design and an existing BrandButton component, ask for a UI change. If Claude applies your convention in the edit, start a fresh chat and ask for a checkout confirmation screen.'],
    tests: ['Try test recovery', 'In a test project that declares pnpm, ask Claude to check a fix. If npm test fails and Claude successfully switches to pnpm test, ask it to run tests in a fresh chat.'],
    checkout: ['Try a checkout edit', 'Use a test project with frontend-design and a checkout.html file in a subfolder. Enable path memory above. If Claude misses the file and then edits it, try another edit in a fresh chat.'],
    notes: ['Try a meeting recap', 'Copy the sample prompt. If the reply uses the three headings, exit and reopen Claude in the same project. Ask “Draft meeting minutes. We chose Friday. Sam will book a room.” Check for the headings, then ask for a plain-text recap this time.']
  }
  setup.querySelector('.first-task summary').textContent = taskInstructions[task][0]
  el('firstTask').textContent = taskInstructions[task][1]
  const paths = el('paths').checked
  const {commands, next} = buildSetupCommands({
    windows, paths, auto, privateMode: el('privateMode').checked, task
  })
  el('commands').textContent = commands
  el('statusText').textContent = ''
  el('shared').textContent = ''
  el('nextSession').textContent = 'Next time, run '+next+' from the same project.'
}
const opensApp = device === 'mac' || device === 'windows'
const lead = {
  phone: 'SkillRefit runs on your computer. Send yourself the link and set it up there.',
  linux: 'Paste this once in your terminal. It works in all your projects.'
}[device] || 'Claude opens with the setup request filled in. Press Enter, then approve the command.'
el('openClaude').href = claudeLink
el('openClaude').hidden = !opensApp
el('share').hidden = device !== 'phone'
let launchCheck
function launched() {
  // Browsers never say whether an app opened. Losing focus is the best available hint.
  clearTimeout(launchCheck)
  el('setupLead').textContent = 'Opening Claude. Press Enter there, then approve the command.'
  launchCheck = setTimeout(() => {
    if (document.hasFocus()) el('setupLead').textContent = 'Claude didn’t open? Paste the command below in your terminal instead.'
  }, 2500)
}
el('openClaude').onclick = launched
el('claudeSite').onclick = () => {
  // The link itself opens the page, so a blocked clipboard never stops the visitor.
  navigator.clipboard?.writeText('haider1998/SkillRefit').then(
    () => { el('siteStatus').textContent = 'Copied haider1998/SkillRefit. On Claude’s page choose Add, then Add marketplace, and paste.' },
    () => { el('siteStatus').textContent = 'On Claude’s page choose Add, then Add marketplace, and enter haider1998/SkillRefit.' })
}
function openSetup() {
  install()
  clearTimeout(launchCheck)
  el('setupLead').textContent = lead
  if (!setup.open) setup.showModal()
}
for (const link of document.querySelectorAll('.install')) {
  link.onclick = event => {
    if (!setup.showModal || event.metaKey || event.ctrlKey) return
    event.preventDefault()
    task = link.id === 'tryExample' ? example : 'notes'
    setup.querySelector('.first-task').open = true
    el('oneProject').open = link.id === 'tryExample'
    openSetup()
    if (link.classList.contains('launch') && opensApp) el('openClaude').click()
  }
}
function followInstallLink() {
  const [anchor, query] = location.hash.split('?')
  if (anchor !== '#install' || !setup.showModal) return
  const options = new URLSearchParams(query)
  task = Object.hasOwn(examples, options.get('example')) ? options.get('example') : 'notes'
  setup.querySelector('.first-task').open = true
  if (options.has('os')) windows = options.get('os') === 'windows'
  for (const id of ['privateMode', 'paths', 'auto']) {
    if (options.has(id)) el(id).checked = options.get(id) === '1'
  }
  el('oneProject').open = options.has('os') || options.has('example')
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
  if (!el('oneProject').open) return shareLink(siteUrl+'#install', 'Install SkillRefit', 'shared')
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
  if (!video.src) video.src = matchMedia('(max-width: 700px)').matches ? watch.dataset.phone : watch.href
  video.play().catch(() => video.focus())
}
film.querySelector('.close').onclick = () => film.close()
for (const link of film.querySelectorAll('a[href^="#demo?"]')) {
  link.onclick = () => {
    film.close()
    if (location.hash === link.hash) readReplay()
  }
}
film.onclose = () => {
  video.pause()
  if (video.readyState) video.currentTime = 0
}
