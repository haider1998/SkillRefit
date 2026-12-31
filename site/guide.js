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
  // Opens a new terminal session with the prompt in the box. The person reads it and presses Enter.
  if (!matchMedia('(hover: none) and (pointer: coarse)').matches) {
    const open = document.createElement('a')
    open.className = 'open-claude'
    open.href = 'claude-cli://open?q=' + encodeURIComponent(prompt.textContent.trim())
    open.textContent = 'Open in Claude Code ↗'
    open.title = 'Nothing sends until you press Enter. If nothing opens, copy the prompt.'
    prompt.previousElementSibling.append(open)
  }
}
