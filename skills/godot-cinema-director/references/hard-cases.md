# Hard cases

Starting points. Draw the sheet every time: these are the scenes where the numbers pass and the picture doesn't.

**Three people at a table.** There are three lines, not one. Choose the line of the two who matter in this part and declare it (`"axis": ["june", "theo"]`). The third person is drawn on whichever side they fall. When the conversation turns to the third, change the line in a shot that shows all of them, or on the look of someone who turns their head. Give every seated person their own `floor` and `foot` (see `math.md`, section 5).

**Very different heights** (adult and child, standing and seated). Each camera at the eye level of whoever is **looking**, not whoever is seen: the child is seen a little from above and the adult a little from below. Use `elevation` 10 to 25 one way and the same number negative the other way. To take the child's side, keep the camera at the child's height in both: the usual choice when the child is the one we feel for.

**A tiny room.** The walls are thin boxes: take away the one behind the camera, as in a studio, and say so in a note (`_wall`). Then keep the light it was giving. Don't solve it with a wide lens on a face. If a wall can't go, shoot through the door.

**Someone walks and talks.** Three choices, simplest first: they come toward a still camera and grow; they cross the frame and we cut before they leave; the camera goes along (`people_to` with `to`). Measure the real walk in Godot before you trust the check.

**A back to the camera.** From behind (`azimuth` 150 to 180) we don't know what they feel, and that's the use of it. Keep it for the moment they decide, and give the face afterwards, or never.

**Two people far apart** (a street, a stairway, a phone call). They don't fit, and shouldn't. Use the same size, mirrored, with the empty side toward each other. On the phone there's no real line between them: invent one and keep it, one looks left and the other right.

**Someone lying down.** The math expects a standing body. Give `pos` and `target`. From above it's rest or helplessness; from the pillow it's company.

**A mirror or a screen.** The reflection looks the other way, so the line flips. Choose: either the whole exchange happens in the glass, or only one shot does.

**A crowd.** Three people near the camera and noise behind make a crowd. Keep the subject the only one who is still, or the only one who moves.

**It passes everything and it's dull.** Take out the shot that only repeats the line. Hold one of the others longer. Then ask what we aren't being shown, and put the camera where we'd have to wonder.

## A conversation, before and after

The same 14 seconds. Two people face each other, one meter and a half apart; a tall shelf stands in front of them.

Before: one wide shot from straight ahead, then a cut to whoever speaks, five times, all the same size. The shelf stands between us and them, and nothing tells us which line hurts.

After:

1. `two`, `azimuth` 45: past the shelf, both whole. We know where they are.
2. The one who accuses, MS.
3. The one who answers, MS, mirrored. The cut comes when the accusation ends, so we see it land before the reply.
4. The first again, MCU, `closer` 1.12, no words. This is the shot the scene is about.
5. The other, CU, for the only line that asks for something.
6. The first, WS, `reversed_lead`: the room behind her is as big as what she lost.

Sizes only tighten until 5, so 6 feels like falling.
