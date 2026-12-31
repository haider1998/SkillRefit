// The plugin's own first checks on a sentence, for the rule box. A test keeps them equal to scripts/lessons.py.
const TEMPORARY = /\b(?:(?:in|for|during|within) (?:just |only )?this (?:chat|conversation|session|thread|task|turn|response|reply|answer|message|run|pr|pull request|branch)|this (?:chat|conversation|session|task|time) only|just this (?:once|time|chat|session|task)|this one time|this time|for now|for today|for the moment|temporarily|today only|(?:only|just) (?:for )?today|until (?:(?:i|we) (?:say|tell)|further notice|tomorrow|tonight|next (?:week|month)|the end of|(?:mon|tues|wednes|thurs|fri|satur|sun)day))\b|^(?:from now on|going forward),? (?:just )?today\b(?!['’])|\btoday[.!]?$/i
const HERE = /\bthis (?:project|repo|repository|codebase)\b|\b(?:project|repo)[- ]only\b/i

// 'now' is dropped, 'here' stays in one project, 'kept' goes everywhere.
function judgeRule(text) {
  return TEMPORARY.test(text) ? 'now' : HERE.test(text) ? 'here' : 'kept'
}
// "From now on, Start in Figma." and "start in Figma" are the same rule.
function tidyRule(text) {
  const said = text.replace(/\s+/g, ' ').trim().replace(/^(?:from now on|going forward)[, ]*/i, '').replace(/[.!\s]+$/, '').slice(0, 56)
  const first = said.split(' ')[0]
  // Keep "I", "CSS" and "TypeScript" as they are.
  return /^[A-Z][a-z]*$/.test(first) && first.length > 1 ? said[0].toLowerCase() + said.slice(1) : said
}
if (typeof module !== 'undefined' && module.exports) module.exports = {judgeRule, tidyRule}
