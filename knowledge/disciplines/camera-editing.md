# Choosing a viewpoint and cutting between shots

Design a sequence that keeps viewers oriented and controls when they learn something new. Prepare a floor plan, lens tests, a shot list that explains each move and an edit you can play with sound.

## What changes when the camera moves?

Camera position determines the size of a nearby object relative to a distant one in perspective. From a fixed position, changing focal length mainly changes the field of view. If you back up to keep a face the same size on a longer lens, the background appears larger relative to the face. Test the lens change and the camera move separately.

For an ideal rectilinear lens focused at a distance, the angle of view along one axis is approximately `2 × atan(d / (2f))`. Use the active sensor dimension `d` on that axis and focal length `f` in the same units. A 50 mm lens on a sensor with an active width of 36 mm gives a horizontal angle of 39.6°. On a 24 mm width, it gives 27.0°. Check sensor orientation, pixel aspect ratio and crop. Measure actual coverage again for a physical lens at close focus. [Edmund Optics explains the relationships between sensor size, focal length and field of view](https://www.edmundoptics.com/knowledge-center/application-notes/imaging/understanding-focal-length-and-field-of-view/).

| Control | Choice and test |
|---|---|
| Depth of field | With lens and focus distance fixed, a smaller f-number gives a wider aperture and a narrower range of acceptable sharpness. Check the eyes and ticket date at the intended viewing size. See the [optics guide to depth of field](https://www.edmundoptics.com/knowledge-center/application-notes/imaging/depth-of-field-and-depth-of-focus). |
| Rack focus | Pull focus from the hand to the face as the reaction begins to matter. Mark both distances and the timing of the pull. Does focus arrive before the clue disappears? See [the University of Arkansas guide to cinematography](https://uark.pressbooks.pub/movingpictures/chapter/cinematography/). |
| Motion blur | Exposure per frame in seconds is `(shutter angle / 360°) / fps`. At 24 fps a 180° shutter gives 1/48 second. Shorter exposures sharpen moving edges but can make motion look choppy. Test a pan across a row of posts. See [ARRI's technical notes, pp. 4–7](https://www.arri.com/resource/blob/178016/ad23969317dafff402f0902d47bb4ab7/alexa-studio-electronic-and-mirror-shutter-white-paper-data.pdf#page=4). |

## From floor plan to camera move

Draw paths, doors, sightlines and the axis of action on the [blocking plan](staging.md). Decide what the audience may see at the opening, turning point and end of the shot. Record the reason for the camera choice in `camera.purpose`. Test it with simple geometry before committing to lenses and lighting.

- A *wide shot* shows spatial relationships. A *full shot* shows where the feet bear weight. Use a *medium shot* for conversation and hands, a *close-up* for a small reaction and an *insert* for a decisive detail. A *two-shot* keeps both actors in frame. A *point-of-view shot* shows what a character sees.
- Leave negative space, a relatively quiet area of the frame, ahead of a look or a movement. Try taking that space away as a character feels cornered. After a vertical crop, can we still see the destination of the movement and read the title?
- A pan or tilt rotates the camera. A dolly moves it through space. A zoom changes focal length. Before pushing in on an actor, try holding still. To reveal a passenger from behind a post, track sideways and compare foreground and background movement.
- Choreograph the trigger, path, speed changes and final position. Rehearse with the actors. If the camera arrives too soon, viewers may read the ticket before the character raises it.

## Diagnosing a cut

The [editing chapter of *Moving Pictures*](https://uark.pressbooks.pub/movingpictures/chapter/editing/) discusses continuity, screen direction, motion and parallel editing. Use these conventions to investigate an awkward cut.

1. Draw a line between the actors or along the path of travel. Under the **180° rule**, shoot the reverse from the same side of the line. If A looks screen right, B facing A should look screen left. Match gaze height too. To cross the line, show the move or reestablish the geography in a wide shot.
2. When cutting between similar framings of the same subject, try changing the angle by about **30°** to avoid a jump. Also try a change in shot size. This angle concerns camera placement and is independent of shutter angle. See [DePaul University's teaching notes](https://condor.depaul.edu/dtudor/Non-continuity%20editing.html).
3. In *shot/reverse shot*, cut to the person whose behavior we need to read. An *eyeline match* connects a look to a target consistent with its direction and distance. A *match on action* continues the same phase of movement without repeating the instant a hand touches a prop.
4. In a *J-cut*, sound from the next shot arrives before the picture. In an *L-cut*, sound from the previous shot continues under the new picture. Try both on a listener's reaction. [Adobe illustrates the audio and picture edit points](https://www.adobe.com/creativecloud/video/discover/j-cut-and-l-cut.html).

## What film history can teach an editor

The [National Science and Media Museum](https://www.scienceandmediamuseum.org.uk/objects-and-stories/very-short-history-of-cinema) traces the Lumière screenings in Paris in 1895, synchronized dialogue in *The Jazz Singer* (1927) and wider screen formats in the 1950s. Stage the same action three ways. Let the image carry all the information, use an offscreen sound to direct a look, then use a wide frame to hold two reactions at once.

Indonesia's [Museum Penerangan](https://muspen.komdigi.go.id/collections/video-film-darah-dan-doa) dates the first day of filming of Usmar Ismail's *Darah dan Doa* to March 30, 1950. In historical research, distinguish the shooting date, period depicted and version of the print you watched. Check for cropping before judging the original composition.

In these [examples from editing history](https://uark.pressbooks.pub/movingpictures/chapter/editing/), *Way Down East* (1920) cuts between danger and a rescue attempt. *Cross-cutting* encourages us to infer that both actions are happening at once. Eisenstein's montage in *Battleship Potemkin* (1925) builds emotion through collisions and repetitions of images. Edit the same footage first as two converging actions and then as a series of associations. Ask viewers which events they thought were simultaneous.

## Platform exercise

Open on a locked wide shot. The train exits screen right. Cut as Rani smooths the ticket and continue her thumb movement in the insert. In one version, carry the sound of the wheels across the cut. In another, start the rustle of paper before the ticket fills the screen. Put `l-cut` or `j-cut` in the incoming shot's `story.transition` and match the cue to its source shot. The annotation records editorial intent. Check the actual sound against playback.

A face may look too wide if the camera gets too close. A reverse angle may send the train back the way it came. A late focus pull may hide the text. Test distance, side of the axis and focus marks one at a time. If the move jerks, inspect screen speed at the beginning and end before adding blur.

## Review at playback speed

- [ ] Location, direction of travel, distance between characters and gaze targets stay clear across the cut and in the final crop.
- [ ] Essential details stay sharp for the entire reading window. Check fast movement, objects crossing the lens and frame edges.
- [ ] Watch muted, then with sound. Record cut frames, movement triggers and the reason for each break in continuity.

Accept the sequence when viewers can say who sees what, follow the action across cuts and pick up the clue on time. Any deliberate shift in orientation or time should serve the story and have been tested in the clip.
