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

// Replays the synthetic hook results from bench/demo.py.
const fields = ['request', 'result', 'output'].map(id => document.getElementById(id))
const scenes = [
  fields.map(field => field.textContent),
  ['Build a marketing page', '0 reminders', 'No admin table requested. SkillRefit adds nothing to the prompt.'],
  ['skillrefit undo compact\n> Build another admin table', '1 reminder · 1 preference', 'Admin tables in this project use the existing DataGrid component.']
]
const choices = document.querySelectorAll('.choices button')
choices.forEach((button, index) => {
  button.onclick = () => {
    choices.forEach(choice => choice.setAttribute('aria-pressed', String(choice === button)))
    fields.forEach((field, i) => { field.textContent = scenes[index][i] })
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
