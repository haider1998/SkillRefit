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
if (typeof module !== 'undefined' && module.exports) module.exports = {buildSetupCommands}
