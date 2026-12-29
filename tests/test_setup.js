const {test} = require('node:test')
const assert = require('node:assert/strict')
const {buildSetupCommands, detectDevice, setupRequest, claudeLink} = require('../site/setup.js')
const {spawnSync} = require('node:child_process')

test('first run is plain quickstart with no extra skill or global opt-in', () => {
  const {commands,next} = buildSetupCommands()
  assert.match(commands, /git clone/)
  assert.match(next, / quickstart$/)
  assert.doesNotMatch(commands, /analytics on|profile join|--remember-paths/)
})

test('all option combinations preserve ordering and resume command', () => {
  for (const windows of [true,false]) for (const auto of [true,false])
    for (const paths of [true,false]) for (const privateMode of [true,false])
      for (const task of ['notes','figma','proxy','checkout','design','tests']) {
        const {commands,next} = buildSetupCommands({windows,auto,paths,privateMode,task})
        if (privateMode) {
          assert.ok(commands.indexOf('analytics off') < commands.lastIndexOf(next))
          if (commands.includes(' enable ')) assert.ok(commands.indexOf('analytics off') < commands.indexOf(' enable '))
        } else assert.doesNotMatch(commands, /analytics off/)
        assert.equal(commands.includes('profile join studio'), ['figma','proxy'].includes(task))
        assert.equal(commands.includes('--remember-paths'), paths)
        assert.equal(commands.includes('plugin install'), auto)
        assert.ok(commands.includes(next))
        if (windows) assert.match(commands, /& \{[\s\S]+\n\}/)
        else if (process.platform !== 'win32') assert.equal(spawnSync('sh',['-n'],{input:commands,encoding:'utf8'}).status, 0)
      }
})

test('Unix commands abort after failure instead of continuing with activation', {skip:process.platform==='win32'}, () => {
  const {commands} = buildSetupCommands({privateMode:true})
  // Stub clone and launcher. The reporting change fails, so quickstart must not run.
  const shell = 'git(){ return 0; }; python3(){ if [ "$2 $3" = "analytics off" ]; then return 1; fi; echo ACTIVATED; };\n'+commands
  const result = spawnSync('sh',['-c',shell],{encoding:'utf8'})
  assert.notEqual(result.status,0)
  assert.doesNotMatch(result.stdout,/ACTIVATED/)
})

test('each device gets its own route', () => {
  const cases = [
    ['mac', {userAgent:'Macintosh', platform:'MacIntel', maxTouchPoints:0}],
    ['phone', {userAgent:'Macintosh', platform:'MacIntel', maxTouchPoints:5}],
    ['phone', {userAgent:'iPhone', platform:'iPhone', maxTouchPoints:5}],
    ['phone', {userAgent:'Linux; Android 16', platform:'Linux armv8l', maxTouchPoints:5}],
    ['windows', {userAgent:'Windows NT 10.0', platform:'Win32', maxTouchPoints:10}],
    ['linux', {userAgent:'X11; Linux x86_64', platform:'Linux x86_64', maxTouchPoints:0}]
  ]
  for (const [expected, device] of cases) assert.equal(detectDevice(device), expected)
})

test('the Claude link carries the whole setup request', () => {
  const url = new URL(claudeLink)
  assert.equal(url.protocol, 'claude:')
  assert.equal(url.searchParams.get('q'), setupRequest)
  assert.match(setupRequest, /claude plugin install skillrefit --marketplace haider1998\/SkillRefit/)
  assert.ok(setupRequest.length < 5000)
})
