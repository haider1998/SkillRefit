"""Local intent signals. Never rewrite labels, command strings or the user's prompt."""
import re

# Map phrases, not individual ambiguous words such as 'minutes' or 'cost'.
PHRASES = [
    (r"(?:meeting|call|team sync) (?:recaps?|minutes|notes|summar(?:y|ies))|minutes of (?:the )?meeting", "meeting recap"),
    (r"(?:travel|trip|business trip) (?:expenses?|costs?|spending)", "travel expense"),
    (r"(?:supplier|vendor) (?:invoices?|bills?)", "supplier invoice"),
    (r"(?:shipment|shipping|delivery) receipts?", "shipment receipt"),
    (r"service handovers?|service handoffs?", "service handover"),
    (r"(?:checkout|payment page) (?:reviews?|critiques?)", "checkout review"),
    (r"(?:browser|web app) regressions?", "browser regression"),
    (r"(?:study|revision) (?:plans?|schedules?)", "study plan"),
]
ALIASES = [(re.compile(r"\b(?:" + phrase + r")\b", re.I), name) for phrase, name in PHRASES]
DURABLE = re.compile(
    r"\b(?:always (?:use|keep|make|prefer|include|return|give|write|format|show)|"
    r"from now on|going forward|by default|remember (?:that|to|this)|"
    r"for (?:all )?future|as (?:my |our |the )?(?:project )?default)\b", re.I)
UNSAFE = re.compile(
    r"[“”\n\r<>@\[\]`\"?]|://|\b(?:if|unless|when testing|maybe|might|sometimes|usually|"
    r"can you|could you|someone|someone else|says?|said|suggests?|quoted?|pasted|example|"
    r"never|not|no|only|without|except|temporary|today|once|skip|avoid|"
    r"just this|for now|one.off|this time|this session|this task|this run)\b|n['’]t\b", re.I)


# Claude Code runs the prompt hook for these too, with no field that says a person did not type them.
MACHINE = re.compile(r"\s*(?:<(?:task-notification|agent-message|teammate-message|cross-session-message|channel)\b|"
                     r"Another Claude session sent a message:|# Autonomous loop check|<<autonomous-loop)")
# Claude Code marks what was pasted, and adds notes of its own, inside a typed message.
INSERTED = re.compile(r"<(pasted_content|system-reminder)\b[^>]*>.*?(?:</\1\b[^>]*>|\Z)", re.S)


def typed_text(event):
    """The part of a prompt the user typed, or None when no person wrote it."""
    prompt = event.get("prompt", "")
    if (not isinstance(prompt, str) or event.get("is_meta") or MACHINE.match(prompt)
            or event.get("origin") in ("scheduled", "agent", "task", "system")):
        return None
    typed = INSERTED.sub(" ", prompt)
    return prompt if typed == prompt else typed.strip()


def durable(text):
    return (len(text) <= 350 and not UNSAFE.search(text)
            and bool(DURABLE.search(text)))


def canonical(text):
    for pattern, replacement in ALIASES:
        text = pattern.sub(replacement, text)
    return text


def brief_request(text):
    if len(text) > 160 or UNSAFE.search(text):
        return False
    text = re.sub(r"^(?:please |always |from now on[, ]+|by default[, ]+|going forward[, ]+|"
                  r"remember (?:that |to )?|for this project[, ]+)+", "", text.strip())
    text = re.sub(r"[, ]+(?:by default|from now on|going forward|in this project)[.!]?$", "", text)
    noun = r"(?:final |completion |closing )?(?:report|summar(?:y|ies)|answer|response|repl(?:y|ies)|recap|handoff)s?"
    adj = r"(?:brief|short|concise|succinct|to the point)"
    return bool(re.fullmatch(
        rf"(?:(?:keep|make) (?:the |your |my )?{noun} {adj}|"
        rf"(?:i prefer|give me|use|write) (?:a |an )?{adj} {noun}|"
        rf"(?:respond|reply|summarize) (?:briefly|concisely|succinctly))[.!]?", text))
