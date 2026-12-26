const menu = document.querySelector('.menu')
const nav = document.querySelector('nav')
function toggleNav(open) {
  nav.classList.toggle('open', open)
  menu.setAttribute('aria-expanded', String(open))
}
menu.onclick = () => toggleNav(!nav.classList.contains('open'))
nav.onclick = () => toggleNav(false)
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && nav.classList.contains('open')) {
    toggleNav(false)
    menu.focus()
  }
})

const copy = document.querySelector('#clipboard')
let reset
copy.onclick = async () => {
  const code = document.querySelector('pre code')
  const label = copy.querySelector('span')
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

// A fixed seed keeps the circuit illustration stable across loads.
let seed = 43
function random() {
  seed = seed * 16807 % 2147483647
  return seed / 2147483647
}
const dust = document.querySelector('#dust')
for (let i = 0; i < 210; i++) {
  const dot = document.createElementNS('http://www.w3.org/2000/svg', 'circle')
  dot.setAttribute('cx', random() * 820 - 410)
  dot.setAttribute('cy', random() * 520 - 260)
  dot.setAttribute('r', random() * 1.45 + .3)
  dot.setAttribute('opacity', random() * .8 + .2)
  dust.append(dot)
}

// Short-summary walkthrough. Hook behavior is reproduced in bench/brief_demo.py.
const steps = document.querySelectorAll('.timeline button')
const fields = ['ask', 'advice', 'answer'].map(id => document.getElementById(id))
const scenes = [
  fields.map(field => field.textContent),
  ['Please keep the final summary brief.',
    'A second short reply in another session matches your request. SkillRefit starts a trial for this project.',
    'Updated the checkout button. Tests passed.'],
  ['Fix the login button.',
    'The preferred completion report is brief, with up to three bullets.',
    'Fixed the login button. All 12 tests passed.'],
  ['Explain the login fix in detail.',
    'No reminder. You asked for details, so the short-summary preference stays out of this request.',
    'The button stayed disabled after a failed login. I reset it when the request ends and added a test that retries after a wrong password.']
]
const next = document.querySelector('#next')
const play = document.querySelector('#play')
const chat = document.querySelector('.chat')
const compare = document.querySelector('#compare')
function compareReminder(enabled) {
  compare.setAttribute('aria-checked', String(enabled))
  compare.querySelector('span').textContent = enabled ? 'On' : 'Off'
  document.querySelector('.context').hidden = !enabled
  document.querySelector('#answer').textContent = enabled ? scenes[2][2] :
    'I investigated the login form and found that the button stayed disabled after a failed attempt. I updated the error handler to reset the button, added a regression test and ran all 12 tests. They all passed.'
}
compare.onclick = () => {
  pause()
  compareReminder(compare.getAttribute('aria-checked') !== 'true')
}
let current = 0
let timer
function pause() {
  clearInterval(timer)
  timer = null
  play.textContent = current === 0 || current === 3 ? '▶ Play all' : '▶ Resume'
}
function showStep(index) {
  current = index
  compare.hidden = index !== 2
  compareReminder(true)
  steps.forEach((step, i) => {
    step.setAttribute('aria-pressed', String(i === index))
    step.classList.toggle('done', i < index)
  })
  fields.forEach((field, i) => { field.textContent = scenes[index][i] })
  document.querySelector('.context b').lastChild.textContent =
    [' SkillRefit', ' SkillRefit', ' Reminder sent to Claude', ' SkillRefit'][index]
  document.querySelector('#count').textContent = (index + 1) + ' / 4'
  next.querySelector('span').textContent = ['Next session','Try a task','Ask for details','Start over'][index]
  chat.classList.remove('enter')
  void chat.offsetWidth
  chat.classList.add('enter')
  if (index === 3 || !timer) pause()
}
steps.forEach((step, i) => {
  step.onclick = () => { pause(); showStep(i) }
})
next.onclick = () => { pause(); showStep((current + 1) % steps.length) }
play.onclick = () => {
  if (timer) return pause()
  if (current === 3) showStep(0)
  if (current === 2) compareReminder(true)
  play.textContent = 'Ⅱ Pause'
  timer = setInterval(() => showStep(current + 1), 5200)
}
document.addEventListener('visibilitychange', () => { if (document.hidden) pause() })

const factors = document.querySelectorAll('.factors button')
const examples = document.querySelectorAll('.example')
const nodes = document.querySelectorAll('.node')
document.querySelectorAll('[data-key]').forEach(control => {
  control.onclick = () => {
    const key = Number(control.dataset.key)
    factors.forEach((button, index) => {
      button.setAttribute('aria-pressed', String(index === key))
      examples[index].hidden = index !== key
      nodes[index].classList.toggle('active', index === key)
    })
  }
})

const motion = matchMedia('(prefers-reduced-motion: reduce)')
const hero = document.querySelector('.hero')
const layers = document.querySelector('.layers')
hero.addEventListener('pointermove', event => {
  if (motion.matches || event.pointerType !== 'mouse') return
  const box = hero.getBoundingClientRect()
  const x = (event.clientX - box.left) / box.width - .5
  const y = (event.clientY - box.top) / box.height - .5
  layers.style.transform = 'perspective(900px) rotateX(' + (-9*y) + 'deg) rotateY(' + (12*x) + 'deg)'
})
hero.onpointerleave = () => { layers.style.transform = '' }
