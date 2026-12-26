// The prompts and examples stay readable even without clipboard access or JS.
for (const prompt of document.querySelectorAll('article blockquote')) {
  const button = document.createElement('button')
  button.type = 'button'
  button.textContent = 'Copy prompt'
  button.setAttribute('aria-live', 'polite')
  let reset
  button.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(prompt.textContent)
      button.textContent = 'Copied'
    } catch {
      const range = document.createRange()
      range.selectNodeContents(prompt)
      window.getSelection().removeAllRanges()
      window.getSelection().addRange(range)
      button.textContent = 'Text selected'
    }
    clearTimeout(reset)
    reset = setTimeout(() => { button.textContent = 'Copy prompt' }, 2200)
  })
  prompt.previousElementSibling.append(button)
}
