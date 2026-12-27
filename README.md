# Lantern Cinema Kit

Skills for AI coding agents, such as Claude Code, OpenCode, Codex and Gemini CLI, for people who have a scene on paper and want to see it on a screen. Shots, cameras, cuts, light, sound and music, for animation, game scenes and short films of any genre.

**Never directed anything?** Say: *"I have this scene. What do I film first?"*

| Skill | What it does | Use it when |
|---|---|---|
| **scene-to-screen** | Takes you from the written scene to a shot list, a sound sheet, a rough cut and a last check | you don't know where to begin; you film with a phone, a 3D program or anything else |
| **godot-cinema-director** | Turns "a close-up, a little to the side" into an exact camera, and checks the whole scene before you record | you film scenes in Godot 4 |
| **story-sound** | Decides what is heard, how loud and when, and plans the music | the scene feels empty, a sound is louder than the others, or the music doesn't fit |

You don't need to call them by name. Ask for what you want, and the AI picks the skill.

## Install

### In the Claude app (claude.ai or desktop)

1. Open **Customize > Plugins > Add**.
2. Choose **Add marketplace > Add from a repository** and type `Brairu/lantern-cinema-kit`.

Or download the zip and choose **Add > Upload plugin**.

### In Claude Code

```
claude plugin marketplace add Brairu/lantern-cinema-kit
claude plugin install lantern-cinema-kit@lantern-cinema-kit
```

To try it from a folder or a zip without installing: `claude --plugin-dir ./lantern-cinema-kit.zip`

### In OpenCode, Codex, Gemini CLI, Qwen Code, Antigravity, Copilot CLI or Cursor

```
git clone https://github.com/Brairu/lantern-cinema-kit
python lantern-cinema-kit/install.py opencode
```

Change `opencode` to `codex`, `gemini`, `qwen`, `antigravity`, `copilot` or `cursor`. Add `--project path/to/folder` to install in one project only, and `--dry-run` to see what it would do. It never overwrites a file of yours unless you say `--replace`, which is also how you update.

No Python? Copy the folders inside `skills` to `.agents/skills`, in your project or in your home folder. All of these programs read it, and so do many others.

### Which programs, and how sure we are

| Program | Skills | How we know |
|---|---|---|
| Claude Code | yes | made and used in it |
| OpenCode 1.19, Codex 0.180, Gemini CLI 0.74, Qwen Code 0.32 | yes | installed and run in December 2026, with a stand-in for the AI: the program found the skills and offered them to the model |
| Antigravity, Copilot CLI, Cursor (now Grok Build) | should | follows their documentation, not tried yet |
| Others that read `.agents/skills` | should | use `install.py other` |
| A plain chat, such as the ChatGPT or DeepSeek site | by hand | paste the text of a `SKILL.md` at the start of the chat |

If you try one of the "should", tell us in an issue.

### With any model

DeepSeek, GLM, Kimi, Llama and Qwen are models, not programs: you choose them inside one of the programs above, or run them on your own computer. Nothing here asks for a model by name. The skills were written and compared on Claude. Other models haven't been judged yet, and a small one may follow fewer of the rules.

### What you need

The scripts use Python 3. The PNG shot sheet and the contrast check also need Pillow (the SVG sheet doesn't), and the loudness check needs FFmpeg. The camera files are for Godot 4. The advice works without any of them.

## The skills

### scene-to-screen

Six steps, each with something to show at the end: the feeling, the shots, the sound, a rough cut, the filming, the last look. A simple method gives you five or six shots for a short scene. Two templates with a filled example are in [`templates`](skills/scene-to-screen/templates).

> **Try:** "Two friends, a kitchen, a phone camera. Here's the scene. Which shots do I need?"

### godot-cinema-director

You describe each shot in a small file: who, what size, which angle, how long. The scripts compute the camera, draw every shot with stick figures and check about 30 things: crossing the 180 line, a head cropped, the camera inside a wall, a cupboard in front of someone, a jerky move, a face hidden by the app's buttons, a sound that jumps at the cut. It includes a guide to shots, light, genres and pace, a page of [hard cases](skills/godot-cinema-director/references/hard-cases.md), a camera class for Godot, and shaders for rack focus and fisheye in the Compatibility renderer.

> **Try:** "Plan the cameras for this 16-second scene, vertical, and show me the shot sheet."

![Shot sheet: frames of a short scene, drawn with stick figures](docs/shot-sheet.png)

```
python skills/godot-cinema-director/scripts/check_scene.py skills/godot-cinema-director/scripts/example_scene.json
python skills/godot-cinema-director/scripts/shot_sheet.py  skills/godot-cinema-director/scripts/example_scene.json sheet.svg
```

### story-sound

The place underneath, steps that change with the floor and the shoe, breath, the one sound that matters, the voice, and music that follows the scene and leaves when it should. With separate pages for [audio-only stories](skills/story-sound/references/only-sound.md), [comedy](skills/story-sound/references/funny.md) and [fear](skills/story-sound/references/fear.md). It says which free sound libraries you can use in a video that earns money, and a small script finds the sound that is louder than the others.

> **Try:** "Two people are fixing a car in a garage at night. Which sounds do I need, and where does the music come in?"

## Goes well with

[Campfire Story Kit](https://github.com/Brairu/campfire-story-kit), for writing the story itself. You don't need it: these skills only ask that you already have a scene.

## Make it yours

Rules are marked as checked, convention or taste. Taste is ours, and you should change it: put your own rules in your project's instructions file (`AGENTS.md`, `CLAUDE.md` or `GEMINI.md`, depending on the program), and they win over the skills. In the camera skill, every limit is in one table at the top of `check_scene.py`.

## Known limits

- **The camera was tested in Python and in Godot 4.8,** on Windows, in December 2026: 85 tests of the math, 2,560 comparisons between Godot and Python with no difference, and the focus and fisheye shaders in the Compatibility, Forward+ and Mobile renderers. In another version, run `test_camera.gd` once (see [`references/godot.md`](skills/godot-cinema-director/references/godot.md)), and tell us if anything fails.
- The checker sees standing people and boxes. It doesn't see beauty: look at the sheet.
- The AI can't listen to your mix. It can measure loudness and tell you what to listen for.

## Credits

The ideas behind the rules, with links, are in the `references/sources.md` of the camera and sound skills: Walter Murch, Christophe Lino, Tim Smith, Hitchcock and others. Everything is written in our own words, and the example scenes are invented. Two other camera skills were looked at for comparison; nothing was copied from them.

License: [MIT](LICENSE). Use it, change it, share it. Just keep the license notice.
