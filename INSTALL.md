# Install Wingman as a native Mac app

This page is written so an AI coding agent (Claude Code, Codex, Cursor) can follow it for you. You can also follow it yourself.

The easy way: paste this into Claude Code.

```text
Install Wingman on my Mac as a native app. Follow INSTALL.md at https://github.com/YoursSarcastically/wingman, then open it.
```

## Steps

1. **Check the Mac.** Wingman needs macOS 14 or later.

   ```bash
   sw_vers -productVersion
   ```

2. **Check the build tools.** If the first command fails, ask the person to run `xcode-select --install` and wait for it to finish. If neither `uv` nor Python 3.11+ is there, ask before installing [uv](https://docs.astral.sh/uv/).

   ```bash
   xcode-select -p
   uv --version || python3 --version
   ```

3. **Get the code.** Keep this folder. The app's brain lives in it.

   ```bash
   git clone https://github.com/YoursSarcastically/wingman ~/wingman
   ```

4. **Build the app.** One command. It makes a Python environment inside the folder and builds `Wingman.app`. Nothing is installed system-wide.

   ```bash
   cd ~/wingman && make app
   ```

5. **Put it in Applications and open it.** If a Wingman.app is already there, ask before replacing it.

   ```bash
   cp -R ~/wingman/app/build/Wingman.app /Applications/
   open /Applications/Wingman.app
   ```

6. **Hand over to the person.** The app walks them through the rest: the permissions macOS asks for, picking a model, and a practice run that touches nothing. They can pick **Demo** to try it with no key.

If anything fails, this explains what is missing in plain words:

```bash
cd ~/wingman && make doctor
```

## Rules for agents

- Do not use `sudo`.
- Do not type, read or store the person's API keys. They paste the key into the app themselves, and it is saved in their Keychain.
- Do not grant macOS permissions for them. Only they can do that in System Settings.
- Do not delete `~/wingman`. The app needs it.

## Update

```bash
cd ~/wingman && git pull && make app && cp -R app/build/Wingman.app /Applications/
```

macOS may ask for the permissions again after an update, because each build has a new signature.

## Remove

Quit Wingman, then delete `/Applications/Wingman.app`, the `~/wingman` folder and `~/Library/Application Support/Wingman`.
