// The phone menu closes after a choice, a tap elsewhere, or Escape.
{
const menu = document.querySelector('.menu')
menu.addEventListener('click', event => { if (event.target.closest('a')) menu.open = false })
document.addEventListener('pointerdown', event => { if (!menu.contains(event.target)) menu.open = false })
document.addEventListener('keydown', event => {
  if (event.key !== 'Escape' || !menu.open) return
  menu.open = false
  menu.querySelector('summary').focus()
})
}
addEventListener('load', () => setTimeout(() => document.documentElement.classList.add('ready'), 200))
