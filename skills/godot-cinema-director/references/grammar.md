# Grammar: what each choice says

Almost everything here is craft or taste. The math is in `math.md`.

Contents: Vertical video · Angle and height · Movement · The cut · Two people talking · Light · Genres · Horror · Pace

## Vertical video (Shorts, Reels, TikTok)

- **Stack, don't spread.** The frame is tall and narrow. Foreground at the bottom, action in the middle, threat at the top or in the back.
- **Two people side by side don't fit.** Put one near and one far, or alternate close-ups.
- **Over the shoulder** works with the shoulder as a thin strip at the edge. On a small screen, a third of a shoulder becomes a wall.
- **Good movement goes forward, back, up and down.** Sideways shows little and goes by fast: follow the person or shoot on the diagonal.
- **A vertical close-up** shows more body than a wide one for the same face. That's why the cuts are measured on the body, not on the width.
- **Whoever is in charge sits higher.** One standing and one seated tells the relationship without a line.
- **No 2.39:1 black bars.** They'd take 76% of a vertical screen. Bars only suit wide films: 12.8% at the top and at the bottom.
- **A wide version of a vertical film** is another shot list, not a crop. `change_aspect` keeps the same width of the scene, but loses height.

## Angle and height

| Choice | Number | Says |
|---|---|---|
| At eye level | elevation 0 | neutral, beside the person |
| From below | −15 to −35 | threat, or the view of something crawling (camera 0.1 to 0.4 m off the floor) |
| From above | 20 to 50 | small, watched |
| Straight down | 80 to 90 | fate, a map |
| Tilted | 4 to 12 unsettles; 15 to 25 shouts | something is wrong in the house |
| Turning upside down | roll 0 to 180 in 4 s or more | panic, once per series |

## Movement

Every camera that moves needs a reason inside the scene: someone walks, someone looks, something comes closer. With no reason, leave it still.

- **Slow push in** (`proportional`, 1 to 4% per second): the person is understanding something.
- **Pushing in isn't zooming.** Pushing in changes the perspective and puts us in the place. A zoom magnifies and flattens: it feels like someone watching from afar.
- **Slow pull back:** they've been left alone.
- **Circling** when the person hears something: 30 to 90 degrees. The 180 test doesn't apply during the turn; start the line over in the next shot.
- **Snap zoom** (0.15 to 0.35 s, `shock`): on the peak of the sound. Camera still, lens only (`zoom`), and the shot holds after it (`move`). Closing less than 1.4 times is barely seen; 2 times is a scare.
- **Dolly zoom** (1 to 3 s): the person sees the truth. Once per series, it's worth gold.
- **Handheld:** `shake(t, .25, fov, hz=0.6)` breathes; `shake(t, .55, fov, hz=3)` runs. It stops when the person hides.
- **Someone walking:** follow the smooth path of the body, never the head, or the camera bobs with every step.

## The cut

Cut when the question changes, not when the clock says so. In order of priority: emotion, story, rhythm, where the eye is, which side things are on.

- **On the action:** cut with the action already under way, when the hand or head passes half its top speed. The eye is busy and forgives the cut. In one study, a third of these cuts went by unnoticed.
- **J-cut:** the sound of the next picture comes before it. Good for a noise in the dark: we hear it, the person turns, cut. 0.2 to 1 s.
- **L-cut:** the voice goes on and the picture is already the listener. In a conversation, the listener's face is often worth more than the speaker's.
- **Don't cut on every line.** Ping-pong heads are tiring. Stay, come late, come early.
- **Match cut:** shape, place on screen and direction of movement agree. A face that leaves at x 0.42 enters at x 0.42.
- **Between episodes:** close on a picture whose side, shape or sound the next one opens with.
- **From quiet to loud in one cut:** mind the ears. Let the picture carry the peak and keep the volume within the mix.

## Two people talking

The timing: the reply comes almost at once, with the small delay of someone thinking. Never a hole of one or two seconds for no reason, nor one voice on top of the other.

1. Wide, to know where they are. 2. Alternating mediums, same side of the line, same lens, same distance, mirrored azimuths (−40 and +40). 3. When the tension rises, both go to the medium close-up. 4. Whoever is losing the argument gets more empty space around them. 5. The close-up is saved for one line only.

Crossing the line midway swaps the sides: the conversation has soured, or the one talking isn't who we thought.

## Light

- **Before the camera, one line per stop:** who stops, where, which light catches them, from which side, and what is left on the face.
- **Every light has an owner in the scene:** a lamp, a screen, a candle, a window, a street light, a crack in the door, a phone. The audience believes the shadow because they know where it comes from. Not enough light in a shot? Move the person, the camera or the bounce, in that order. Don't invent a spotlight.
- **Light doesn't change at the cut.** If the lamp catches the left side of the face in the wide shot, it does in the close-up too. A light that swaps sides looks like another place or another hour.
- **From the side, from behind or from above.** From the front, only screens and phones, when the script asks. [taste]
- **Distance beats strength.** Half the distance gives four times the light; twice the distance, a quarter. Someone who walks from 2 m to 1 m from the lamp blows out. Set it at the stop, and check one step before.
- **A silhouette is a background brighter than the person.** For the shape in the dark, brighten what's behind it. Darkening everything only erases both.
- **Color says whose place it is.** Give each house its own, and don't change it without a reason in the story. Color only reads by comparison: the blue of the screen looks colder because the lamp beside it is orange. One color leads, the other is an accent.
- **A light going out is an event.** If a lamp dies, someone notices. (The flicker limit is under Horror.)

**How much contrast.** The bright side of the face divided by the dark side. The names are convention; the ranges are a starting point.

| Contrast | In stops | Feels like | Use for |
|---|---|---|---|
| up to 2:1 | 1 | day, conversation, safe house | morning, porch, friends |
| 3:1 to 4:1 | 1.6 to 2 | real night, the face still readable | the usual for night scenes |
| 6:1 to 8:1 | 2.6 to 3 | something is wrong | tension, a person alone |
| above 8:1 | more than 3 | only one side exists | a silhouette, a secret, an instant |

Measure it on a still with `python scripts/face_contrast.py still.png BRIGHT DARK`, two rectangles of skin of the same tone.

**Too dark?** Open the still on a phone with the brightness at half. Can you say what the person feels? If not, raise the bounce light in the color of the place, not the lamp. Pure black only where the script asks for it.

## Genres

Starting points, all of them taste. The story decides.

| | Shots and distance | Camera | Cut | Light |
|---|---|---|---|---|
| **Comedy** | wide enough to see the body and the thing that goes wrong; straight on, at eye level | still, and it stays still while things fall apart | a beat after the joke; the reaction is half of it | even, up to 2:1 |
| **Romance** | the two in the same frame as they get closer; the space between them tells the story | slow, or not at all | late; stay on who's listening | soft, from the side or behind |
| **Drama** | few sizes; save the close-up for one line | still, or a push in nobody notices | on the change of mind, not on the line | from what's in the room |
| **Action, chase** | wide first, so we know where everyone is; keep the same screen direction | goes with the runner; `shake` in small doses | on the action, each shot a new fact | readable silhouettes |
| **Mystery** | details that look like nothing, in passing | follows what the person notices | hides nothing the person saw | darker corners, clear faces |
| **For children** | at the child's height; adults may be cut at the waist | simple, one move at a time | slower: give time to find things | clear, with color |
| **Everyday life** | medium and full shots, people doing things with their hands | still | when the task ends | the hour of the day |

## Horror

What to show, and when, is story work (the **horror-story** skill of Campfire Story Kit helps, if installed). This is how to frame it.


- **Threatening emptiness.** Leave one side of the frame with nothing in it, and darker. The viewer will watch that corner on their own. It works if the emptiness also shows up in shots where nothing happens.
- **Hold longer than normal** before the scare (`hold`: 1.8 times the median). Still camera. The scare comes a little after the point where we expect it.
- **Show the reaction before the thing.** The face that sees, then what it sees, for less time than expected.
- **Don't show it whole.** Fingers on the door frame, a shadow, a curtain moving with the window shut. The whole body only at the end.
- **Suspense or surprise:** when we know and the character doesn't (the shape behind them, unseen), it holds for a long time. When nobody knows, it scares once.
- **The camera as the creature:** low, fisheye, continuous movement, and it never cuts while the creature is the one looking.
- **Through things:** shoot through the gap of a door, between the stairs, from behind a chair. We feel like we're spying.
- **Fisheye** (fov 90 to 110 with the shader): whatever is peeping. A face in it turns comic fast; use it from afar or for an instant.
- **Flickering light:** up to 3 times in a second. Beyond that there's a risk to people with photosensitive epilepsy.
- **Three identical scares become a habit.** Alternate: a false one, one that doesn't come, one that comes from the other side.

## Pace

In recent films a shot lasts, on average, less than 4 s, and in Shorts usually even less. That's an average, not a target. What people feel is the contrast: a scene speeds up because it held before. In each shot, give time to read: about 0.8 s, plus 0.4 s for each new thing the person has to find (taste).
