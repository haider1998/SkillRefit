# Install plan: one button, the right route

Researched 29 December 2026 against SkillRefit 0.5.0-alpha.4, Claude Code 2.1.352 and Claude desktop 20.3155.1. A local prototype of the website button exists. Nothing here has shipped.

## Goal

A visitor clicks **Set up SkillRefit**. Claude opens with the setup request filled in. They press Enter and approve one command.

A website cannot install a plugin silently. Claude's links fill in a prompt but never send it, and the person approves the command. SkillRefit runs hooks on the computer, so that approval should stay.

## What works where

| Where | Can SkillRefit learn automatically? | Shortest route |
|---|---|---|
| Claude Code in a terminal (Mac, Windows, Linux) | Yes | Button or one command |
| Desktop app, Code tab, local session | Yes. It shares user-level plugins with the terminal | Button |
| Desktop app, Cowork | Hooks load. SkillRefit is untested there | Add once to the Claude account |
| Claude Code in the cloud (web or phone) | Unconfirmed. Local data can be lost when the cloud machine is reclaimed | Do not offer yet |
| Ordinary chat (web, desktop, iOS, Android) | No. Hooks are ignored | Do not offer |
| Phone controlling a computer (Remote Control) | Should work, because the session runs on the computer. Untested | Set up on the computer first |

Sources: [component support](https://claude.com/docs/plugins/platform-support.md), [install](https://code.claude.com/docs/en/plugins/install), [cloud environments](https://code.claude.com/docs/en/cloud-environments), [Remote Control](https://code.claude.com/docs/en/remote-control).

## The button

| Visitor | Main button | Then |
|---|---|---|
| Mac or Windows | Opens `claude://code/new?q=…` in the desktop app | Enter, approve |
| Linux | None. The one-line command is shown with a Copy button | Paste, Enter |
| iPhone or Android | Shares a setup link | Open it on the computer, click once |

Everyone also gets one small link, **Set up on Claude's website**. It copies `haider1998/SkillRefit` and opens `claude.ai/customize/plugins`, where the person chooses Add, then Add marketplace, and pastes. No documented link fills this in for them. The plugin then syncs to Claude Code in the terminal and to Cowork on the same account. Sync to the desktop Code tab is unconfirmed.

The full request is `setupRequest` in [setup.js](../site/setup.js). It installs the plugin, checks `python3`, and falls back to the app's own copy of `claude` when the command is missing.

Do not ask "personal or work?" up front. Both use the same install, so the question only matters when a company blocks it.

If the app does not open within about two seconds, show the command. A web page cannot reliably tell whether an app is installed.

`claude://code/new` with `q` is [documented for SSH sessions](https://code.claude.com/docs/en/desktop-ssh-admin.md). The installed app's code also accepts a prompt without SSH details. That form is undocumented and could change, so the command must always stay visible. `claude-cli://open?q=…` is [documented](https://code.claude.com/docs/en/deep-links) for terminals, but only works after someone has used Claude Code once.

## Company route

Give IT a settings block to review:

```json
{
  "extraKnownMarketplaces": {
    "skillrefit": {
      "source": {"source": "github", "repo": "haider1998/SkillRefit"},
      "autoUpdate": true
    }
  },
  "enabledPlugins": {"skillrefit@skillrefit": true}
}
```

If the company uses `strictKnownMarketplaces`, the repository must be on that list too. Pair the block with one page covering what the hooks run, what is stored locally, and that reporting is off by default. See [organization plugins](https://code.claude.com/docs/en/plugins/org.md).

## Fix before promoting the button

1. **Windows.** Hooks call `python3` directly. Windows computers that only have `py` cannot start them, and `onFailure: continue` hides the failure. Add a launcher that works there, or a visible setup check.
2. **Missing Python.** Installation succeeds without it, but nothing is learned. The setup request should check for it.
3. **Updates.** Third-party marketplaces added from the command line do not update automatically by default. Those added through claude.ai do. Explain the switch, or offer it during setup.
4. **`remember` in ordinary chat.** If someone adds SkillRefit to their account, this skill also loads in chat, where it has no lasting local store. It must say so instead of appearing to save.
5. **Python version.** The docs say 3.11+. Saving and recalling a rule also worked on macOS's 3.9.6. Run the full tests on 3.9 before lowering the requirement.

## Anthropic's directory

This would give SkillRefit an "Add in Claude" button. The local directory check passes with no findings. The blocker is that the directory [refuses plugins with hooks](https://code.claude.com/docs/en/plugins/publish.md) unless the publisher is Verified. That needs a paid plan, a proven domain and [Anthropic's approval](https://claude.com/docs/directory/publish.md). The docs do not say whether an individual or a `github.io` address qualifies. Ask before buying a domain.

## Order of work

1. **Prototype the link.** Test on a Mac and a Windows computer: app installed, app missing, and desktop app without the `claude` command. Continue only if it reaches a working install.
2. **Fix Windows and the Python check.** Test on a real Windows computer.
3. **Update the website.** Publish the prototype. Add the IT settings only if people report being blocked.
4. **Test account sync.** Add the marketplace at claude.ai, then check Cowork, the Code tab and a cloud session. Publish only what works.
5. **Ask Anthropic about verification,** then submit if eligible.

Success: a new user goes from the website to a first saved rule in under a minute, with no typing. Test with five people.

## Tested so far

- Clean install from GitHub in an isolated profile: succeeded in 22 seconds.
- Save a rule, then recall it in a second simulated session: passed on Python 3.14.0 and 3.9.6. Hook events were simulated, with no live model.
- Plugin and marketplace validation: passed.
- Prototype: Mac, Windows, Linux and phone routes show the right button. Windows and Linux were simulated in a browser.
- The link opened the desktop app on a Mac with the setup request filled in and unsent.
- Not tested: a full install through the button, real Windows, Cowork, cloud sessions, phones.
