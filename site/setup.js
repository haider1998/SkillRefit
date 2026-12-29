// Shared by the installer and dependency-free tests. Failures stop subsequent setup commands.
function buildSetupCommands({windows = false, auto = false, paths = false, privateMode = false, task = 'notes'} = {}) {
  const repo = 'https://github.com/haider1998/SkillRefit.git'
  const root = windows ? '"$HOME/SkillRefit"' : '~/SkillRefit'
  const launcher = windows ? 'py -3 "$HOME/SkillRefit/skillrefit.py"' : 'python3 ~/SkillRefit/skillrefit.py'
  const clone = 'git clone '+repo+' '+root
  const profile = task === 'figma' || task === 'proxy'
  const lines = [windows
    ? 'if (!(Test-Path '+root+')) { '+clone+'; if ($LASTEXITCODE -ne 0) { throw "Clone failed" } }'
    : '([ -d '+root+' ] || '+clone+')']
  if (privateMode) lines.push(launcher+' analytics off')
  if (paths) lines.push(launcher+' enable --adaptive --learn-brief --remember-paths')
  else if (auto || profile) lines.push(launcher+' enable --if-new --adaptive --learn-brief')
  if (profile) lines.push(launcher+' profile join studio')
  if (auto) lines.push('claude plugin marketplace add '+root+' --scope local',
    'claude plugin install skillrefit@skillrefit --scope local')
  const next = auto ? 'claude' : launcher+(paths || profile ? ' start' : ' quickstart')
  lines.push(next)
  // Fail closed if opt-out, enable or marketplace installation fails. The PowerShell
  // block stops on native-command exit codes without closing the user's terminal.
  const commands = windows
    ? '& {\n  $ErrorActionPreference = "Stop"\n  '+lines.map((line,i) => i && i < lines.length-1
      ? line+'; if ($LASTEXITCODE -ne 0) { throw "Setup failed" }' : line).join('\n  ')+'\n}'
    : lines.join(' &&\n')
  return {commands, next}
}

function detectDevice({userAgent = '', platform = '', maxTouchPoints = 0} = {}) {
  // iPadOS reports itself as a Mac, but no Mac has a touchscreen.
  if (/Android|iPhone|iPad|iPod/.test(userAgent) || (/Mac/.test(platform) && maxTouchPoints > 1)) return 'phone'
  if (/Win/.test(platform)) return 'windows'
  return /Mac/.test(platform) ? 'mac' : 'linux'
}

// Claude fills this in and waits. Nothing runs until the person sends it.
const setupRequest = `Install the SkillRefit plugin for me (https://github.com/haider1998/SkillRefit).

1. Run: claude plugin install skillrefit --marketplace haider1998/SkillRefit
   If the claude command is missing, use the program in the CLAUDE_CODE_EXECPATH environment variable.
2. Run: python3 --version
   SkillRefit needs a python3 command, version 3.11 or newer. If it is missing or older, tell me the simplest fix.
3. Tell me in one or two lines whether it is ready, and to start a new session to use it.`
const claudeLink = 'claude://code/new?q=' + encodeURIComponent(setupRequest)

if (typeof module !== 'undefined' && module.exports) module.exports = {buildSetupCommands, detectDevice, setupRequest, claudeLink}
