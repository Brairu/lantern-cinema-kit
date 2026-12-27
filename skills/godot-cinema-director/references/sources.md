# Where each rule comes from

Researched in December 2026. "Read" = the page was opened. "Known" = common practice; no open source with the number was found. Everything here is summarized in our own words; no text was copied.

## Godot
- Renderers and feature table (Compatibility has no blur and no CompositorEffects, but has screen and depth copies): read, https://github.com/godotengine/godot-docs/blob/master/tutorials/rendering/renderers.rst
- `CameraAttributesPhysical` takes over fov and keep_aspect; blur only in Forward+ and Mobile: read in a copy of the class reference, https://godotrpgcomponents.xyz/class_cameraattributesphysical.html . The 24 mm sensor was measured in Godot 4.8: 50 mm gave 26.99 degrees, with `keep_aspect` switched to KEEP_HEIGHT.
- `Camera3D`, default `keep_aspect` KEEP_HEIGHT: read in the same copy, https://godotrpgcomponents.xyz/class_camera3d.html
- Full screen quad and reading depth, with the Compatibility difference: read, https://docs.godotengine.org/it/4.4/_sources/tutorials/shaders/advanced_postprocessing.rst.txt
- Movie Maker: read, https://docs.godotengine.org/fr/4.5/_sources/tutorials/animation/creating_movies.rst.txt
- `AudioListener3D` in place of the camera, camera blur and color handling in Compatibility: measured in Godot 4.8. Numbers in `godot.md` and in the comments of `focus.gdshader`.

## Continuity and cutting
- 30 and 180 degrees as math, including the least change of size: read, Christophe Lino's thesis, https://core.ac.uk/download/39995464.pdf
- Cost of a cut by position, look, movement and left-right order; pace: read, Galvane et al., AAAI 2015, https://core.ac.uk/download/49557361.pdf
- The 30 degree and 20 mm rules: read, https://en.wikipedia.org/wiki/30-degree_rule
- A cut on action goes unnoticed in a third of cases: read, Tim Smith, 2012, https://ualresearchonline.arts.ac.uk/id/eprint/21187/2/6679.pdf
- J-cut and L-cut: read, https://www.studiobinder.com/blog/what-is-a-j-cut/ (gives no times; the ones here are taste)
- Average shot length, from about 10 s in the 1930s to under 4 s after 2000: read, Cutting et al., https://pmc.ncbi.nlm.nih.gov/articles/PMC3485803
- Priority of the cut (emotion first): known, Walter Murch, "In the Blink of an Eye".

## Vertical
- Shots that change meaning, rule of fifths, one near and one far, vertical and forward movement: read, https://eprints.whiterose.ac.uk/180677/1/EuroMedia2019_52556.pdf
- Eyes near the top third, depth instead of width: read, https://www.studiobinder.com/blog/vertical-video/
- Safe zone: read, https://adaptlypost.com/blog/social-media-safe-zones-2027-complete-guide and https://reap.video/blog/short-form-video-safe-zones . These aren't official, and the two disagree. The first is used. Check in the app now and then.

## Horror
- Emptiness, missing looking room, shooting through objects, close wide lens, fisheye, suspense against surprise: read, American Cinematographer, https://theasc.com/article/shot-craft-halloween-horrors-creating-visual-cues-to-foster-fright/
- Point-of-view push in, open space, unseen threat: read, https://nofilmschool.com/cinematography-camera-horror
- Negative space in modern horror: read, https://www.denofgeek.com/movies/modern-horror-movies-the-rise-of-negative-space/

## Light
- Contrast ratio, (key + fill) : fill, each stop doubles the light: read, https://en.wikipedia.org/wiki/Lighting_ratio
- Fall with the square of the distance: physics. In Godot, `omni_attenuation = 2.0`.
- Contrast ranges by mood: common in film guides. Taste, with no proof.

## Numbers
- Squared shake with a linear fall: read in an example that follows Squirrel Eiserloh's talk (GDC 2016), https://bevy.org/examples/camera/2d-screen-shake/
- Pan of 7 s per picture at 24 fps, with exceptions: read, https://www.reddigitalcinema.com/red-101/camera-panning-speed . The conversion to other rates is ours.
- Sound and picture, −45 to +125 ms: ITU-R BT.1359, read through https://en.wikipedia.org/wiki/Audio-to-video_synchronization
- Three flashes per second: read, WCAG 2.2, https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html
- Not cutting at a joint: read, https://www.nikonusa.com/en/learn-and-explore/a/tips-and-techniques/video-composition-rules-establishing-medium-and-close-up-shots.html
- Body fractions: Drillis and Contini, 1966; origin at https://www.openlab.psu.edu/2018/02/05/proportionality-constants , which warns that they're averages. The values are known.

## Similar skills
- `camera-cinematography` (proyecto26), for Blender: the idea of refusing a camera with something in the way came from it. No text or code was taken.
- `godot-camera-systems` (thedivergentai): gameplay cameras. Looked at for comparison; nothing was taken.
