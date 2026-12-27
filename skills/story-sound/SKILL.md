---
name: story-sound
description: >
  Sound and music for a story of any genre: what is heard in each scene, footsteps, room and outdoor
  ambience, breathing, voice timing, loudness, echo, stereo, and music that follows the scene. Use when
  someone plans, picks, generates, mixes or fixes sound for a short film, animation, game scene, vertical
  video, audio drama, podcast or audiobook, or says "the voice sounds fake", "it feels empty", "the music
  doesn't fit", "one sound is louder than the others", "which sounds do I need?", "where do I find free
  sounds?". Do not use to write the lines, or to fix a sound that jumps at a camera cut in
  Godot (godot-cinema-director).
---

# Sound for stories

> **Hear it first, check after.** Imagine the scene with your eyes closed and decide what makes it work. *Then* use this page to catch what you forgot.

People forgive a rough picture sooner than a rough sound. This skill decides **what is heard, when, how loud and why**, before anyone opens an editor.

Marks: **[checked]** has a source in `references/sources.md`; **[convention]** nearly always works; **[taste]** is a starting point, and the author's ear wins.

You can't hear the result unless the person gives you a way to measure it. Say what you'd listen for, measure what can be measured, and ask them to listen for the rest. Never say a sound "is good" from its file name.

## 1. The sound sheet

Before choosing any file, read the scene and write one line: what should the listener feel, and at which moment does it change? Then fill in the sheet:

| Time or line | What happens | Heard, **the one to follow in bold** | Where it comes from | Loudness | Why |
|---|---|---|---|---|---|

Five layers can be in it. Not every scene needs all five:

1. **Place:** the room or the outdoors, always there underneath.
2. **Body:** steps, cloth, breathing, hands.
3. **Things:** the door, the kettle, the phone. Whatever matters to the story.
4. **Voice.**
5. **Music.**

**One thing leads at a time.** At each moment, write which layer the listener should follow. If two compete, lower one or move it by half a second. Under a line that carries the plot, nothing sudden happens. [convention]

A sound earns its place when it does one of these: says where we are, says what someone is doing off screen, says how someone feels, or changes. If it does none, leave it out.

**Nobody hears a silence from someone who wasn't making a sound.** If a person must "go quiet", give them a noise first: humming, a spoon, a bag of crisps. Then it stops. The same goes for a fridge, birds or a crowd. [convention]

**Who did that?** A click, a beep or a door has no name on it. If it matters who hung up or who left, the action needs an owner: their breath or cloth just before it, their place in the space, or half a word from someone else just after.

## 2. The place

- **No scene is truly silent.** Put a steady room tone or ambience under the whole scene, voices included. Digital silence between lines sounds like the equipment failed. [checked]
- It matters twice for generated or studio voices: they come out too clean, and the shared background is what puts them in the room. [convention]
- **One ambience per place, and the same one each time we return.** A fridge, a clock, a far road: two or three details are enough to recognize it.
- **Let it run across the cuts** inside a scene. Change it when the place changes: a short crossfade for a soft change, a hard cut when the change is the point.
- Ambience can tell time and mood without a line: crickets at night, a neighbor's radio on Sunday, the rain stopping. When one of them stops, people notice. Use that on purpose.

## 3. Steps, breath, cloth

- **Steps depend on the floor and the shoe.** Loose ground (gravel, dry leaves) is told apart from a hard floor by ear alone [checked], and the wrong floor breaks the scene. Write both down:

  | | Bare or socks | Sneaker | Hard sole | Work boot |
  |---|---|---|---|---|
  | Wood | soft thud, a creak now and then | dull, short | knock | low knock, the board answers |
  | Tile or concrete | slap, almost nothing | squeak on turns | sharp click | heavy, a scrape of the heel |
  | Dirt or grass | nearly silent | rustle | press | press, small stones |
  | Gravel | rare, uneven | crunch | heavier crunch | slow, deep crunch |

  Wet changes everything: a squeak on tile, a suck in mud, and it dries out after a few steps indoors.

- **Keep steps low**, almost unnoticed, unless the scene is about them (someone hiding, someone arriving). [taste]
- **Never the same step twice in a row.** Use four or more takes per floor, shuffled, with tiny changes of pitch and volume. The machine-gun repeat is what sounds fake. [convention]
- Steps follow the body: a tired person drags, a hurried one lands harder and closer together, one who stops to listen leaves a gap.
- **Breath says what the face can't.** One breath in before a hard line, a held one while listening. Two or three in a scene; every line is too many.
- Cloth and hands go only where the body moves on screen, quietly.

## 4. Real sounds, few of them

- **Start from one good recording of the real thing.** Stacking five sounds to make a door usually makes mud. Add a second only for something the first lacks (the latch, the weight). [taste]
- Record with a phone when you can: your own kettle, your own stairs. Turn off noise reduction and voice isolation first, because they can erase a rustle. Close to the source, in a quiet room, with a few seconds of silence at the end.
- For free libraries and their licenses, open `references/free-sounds.md`. **Check the license on the sound's own page, on the day you download it**, and write down the credit then, not at the end.
- With a sound generator, ask for one event, with the material, the distance and the place: "single wooden drawer closing, close, small dry room, no music, no voice". Make several and choose. Check whether your plan allows the use you want.

## 5. Voices

- **The reply comes almost at once,** with the small delay of someone thinking. Start with 0.2 to 0.4 seconds between the end of one voice and the start of the next. Cut the silence at the ends of each voice file first, or you'll count it twice. [taste]
- A longer gap is news: the person lied, was hurt, doesn't know. One per conversation says more than five.
- Let people overlap when they'd interrupt.
- Same person, same scene, same distance from the microphone. If someone turns away or leaves the room, the voice loses its high end and gets quieter; it doesn't just drop in volume.
- **Every important word must survive a phone speaker on a bus.** If a line gets lost, lower the rest before raising the voice.

## 6. Loudness

- **Sounds of the same kind should be close to each other.** Someone who sets the volume for the voice must not jump at a cupboard. Run:

  ```
  python scripts/check_levels.py steps/*.wav
  python scripts/check_levels.py final_mix.wav --target -14
  ```

  It needs Python 3 and FFmpeg, only reads, and says how many dB each file is away from the middle of the group.
- **Final mix for YouTube: about -14 LUFS** is its reference. Louder is turned down; quieter is not turned up. [checked] It's a reference, not a goal: a quiet story may stay lower. Other platforms change their numbers, so check theirs.
- **Audiobook for ACX:** each file from -23 to -18 dB RMS, peaks under -3 dB, noise floor no higher than -60 dB RMS, 1 to 5 seconds of room tone at each end. [checked]
- **Keep peaks at or under -1 dBTP**, so the file doesn't distort when it's compressed for the web. [convention]
- **A loud moment is loud by contrast.** Lower what comes before it instead of pushing it up. No sound should hurt. [taste, and kindness]
- Match by ear at the end. Two sounds with the same number can still feel different.

## 7. Space

- **Echo only when the place asks.** Furnished homes are quite dry: measurements in British living rooms averaged around 0.3 seconds. [checked] A church, a stairwell, a tunnel or an empty flat earns its echo. When in doubt, dry.
- **Far away isn't echo.** Far is quieter and duller, with more of the place around it. If a far sound has to be noticed, don't raise it: make a hole for it. Everything else stops half a second before.
- **Left and right say where things are.** Choose one side for each thing, and keep it until it moves. Keep voices near the center unless the position is the point.
- **Don't let the plot depend on stereo.** Many phones play in one speaker or nearly so. [checked] If the side matters, the picture or a line must say it too.
- **Low rumble vanishes on small speakers.** [checked] If a deep sound matters, give it something higher too: a rattle, a creak, a glass trembling.

## 8. Music

**The music follows the scene.** Mark on the sheet where the feeling turns. Music enters, changes or stops there. If the music is already finished and can't change, cut the scene so its strongest moment lands on the music's.

- **It peaks where the scene peaks.** Find the second of the peak in the picture or the text and move the music to meet it.
- **It can't be one continuous sound.** A drone from start to end soon stops being heard. It breathes: enters, grows, thins out, leaves.
- **Leave scenes without it.** Music that comes back after a silence is heard again.
- **Don't say what the scene already says.** If the line is sad and the face is sad, sad music is the third person explaining. Try less, or nothing. [taste]
- **Start it late and end it early.** On the look after the line, not on the line.

| Moment | Try | Avoid |
|---|---|---|
| Ordinary life | nothing, or a few light notes, room to talk | a cheerful loop |
| Tension | few notes, unresolved, space between them | volume rising in a straight line |
| Chase or hurry | a pulse near the pace of the steps, short phrases | everything loud from the first second |
| Relief | the pulse stops, one warm chord, then the place | a new tune |
| Joy | movement, higher notes, the same theme opened up | a fanfare |
| Sadness | one instrument, close, slow | a full string section |
| Anger | short, low, rough, and sudden stops | drums under every line |

All of this table is [taste].

**So that it sounds like one piece of music, and not seven:**

1. Choose **two or three instruments** for the whole story, and one short theme (four to six notes).
2. Keep the key, or a close one. Change speed, register and how many notes.
3. Join two moments with a **crossfade of two to four seconds**, while the ambience goes on underneath. Cut hard only when the scene does.
4. With a music generator, repeat the same instruments, key and tempo in every request, and change only the mood words. Ask for each piece longer than you need, with a clean ending.
5. Listen to all the joins in a row, without the scenes.

## 9. Three special cases

- **Only sound** (audio drama, podcast, narration), a jump in time or place, or many voices: open `references/only-sound.md`.
- **It should frighten:** open `references/fear.md`. **It should be funny:** open `references/funny.md`.
- **With picture in Godot:** a sound may come before its picture, or stay after it. Those cuts, the listener's place in 3D and how close a sound must land to the picture are in **godot-cinema-director**, `references/grammar.md` and `references/godot.md`. The times on your sheet become the `dialogue`, `sounds`, `peaks` and `hits` of its `scene.json`.

## 10. Before publishing

Say these only when they apply, in a line, and only once.

- **Voices of real people:** don't imitate one, with a machine or without, unless that person agreed.
- **Realistic synthetic sound on YouTube:** it asks creators to disclose AI content that seems realistic, such as a real person appearing to say something they didn't. Clearly unrealistic or animated content, and your own cloned voice for a voice-over, don't need it. [checked, December 2026: read the page again before publishing]
- **Licenses:** the list of credits is ready, and no sound came from a source that forbids commercial use if the video earns money.
- **Someone's recorded voice in the background** (a street, a school, a pool): record when it's empty, or ask.

## 11. What to deliver

**Start with one sentence: what sound is doing in this scene.** *"Every sound is an enemy, because she mustn't wake up."* Every choice below obeys it, and what doesn't serve it goes out, however good it is.

**Then the size of the answer follows the size of the scene.**

| The scene | Give |
|---|---|
| Up to about 30 seconds, or one question | the sentence; what happens, in order, in three columns (when, what we see, what we hear); where the music comes and goes, in two or three lines; how to make the two or three sounds that matter; one test. **Aim for 400 words, 500 at most.** No loudness table, no list of everything |
| A longer scene | the full sheet from section 1, the list of files, the music plan, up to three things to listen for |
| A whole film or series | a sheet for each scene and one page of rules: instruments, places, voices |

- **Plant, take away, bring back.** The strongest sound of an ending is one we stopped noticing. Let it run from the first second, stop it, let us miss it, and bring it back changed: nearer, slower, or from the wrong place. Decide with the author whether its return is kind or cruel, because the same sound does both.
- **Play your sentence out to the last sound.** If the idea is "the room stops for her and not for him", then after his noise the room must be heard carrying on. An idea that's only in your explanation isn't in the film.
- **Sound is a cheap crowd.** Two actors and no money: pages, a cough and a chair make a full room, and we see one face hearing them. The crowd counts when it stops.
- **Three events are a scene; eight are a crowd.** In 25 seconds, choose the sounds that carry the story and let the place do the rest. If the scene itself has seven actions, three are heard clearly and the others are almost nothing.
- Music that enters, stops, turns and returns in half a minute is hard to make and harder to follow. One entrance and one exit.
- If they have no money or equipment, say how to record it at home.
- **You may need a few words that aren't in the script:** a name, "Mum's calling", half a reaction. Suggest them, mark each one *(new)*, say what it does, and let the author write it their way. Everything else in the dialogue stays as it is.
- **Animation:** make rough sounds on the storyboard first, and animate to them. A pause is easier to move on a timeline than in a drawing.

The test takes five minutes: play a rough version on a phone to someone who doesn't know the story, and ask what happened, where, and who did it. Repair what they miss, and nothing else.
