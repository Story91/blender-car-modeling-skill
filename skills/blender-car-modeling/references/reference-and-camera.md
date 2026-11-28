# From a concept sheet to a camera

Use three distinct kinds of evidence. Measured hardpoints set real distances. Elevations constrain outlines and proportions. Perspective images describe how the surfaces turn in light. A single perspective cannot determine a unique lens, width, hood section or hidden rear end.

## Prepare the references

1. Split a composite sheet into individual views. Keep the original pixel boundaries and aspect ratio. Assign a source name and note whether the view is orthographic, a perspective render, a drawing or a photograph.
2. For an orthographic side view, mark the two wheel centers. Divide the measured wheelbase by the pixel distance between them to get metres per pixel. Use the same scale for genuine matched elevations. Check rolling radius independently. Perspective foreshortening and stylized wheel openings make the wheel arch an unreliable tyre measurement.
3. Mark the wheel contact line, outer tyre silhouettes, base of the A-pillar, roof peak, ends of the hood shut line, outer lamp ends, and the center of the lower intake. Keep highlights on a separate annotation layer; only put a hard edge there when another view supports one.
4. Place image empties in front, side and top views. Establish wheel cylinders and an envelope. If the front and side sources disagree, keep the measured hardpoints, identify the disagreement, and state which source governs the disputed surface.

## Match a perspective board

In Blender, turn the camera around a target near the vehicle center. Use azimuth for left/right visibility, elevation for the amount of hood or roof, and camera distance and focal length together for the difference in apparent size between the near and far wheels. Adjust shift or framing last. Overlay reference and render with partial opacity and compare landmarks across the entire car. A close nose with a drifting roofline usually means a camera error.

Save the camera as an object, keeping its transform, sensor size, lens or orthographic span and shifts. Keep the same aspect ratio, percent scale and crop on every revision. Record the light rig separately. Match the previous render to the same camera first if it has only survived as a screenshot.

## Build an evidence set

Use the front three-quarter for the hood, grille and front fender. Use the rear three-quarter for the rear screen, rear fender and bumper return. Cross-check wheel openings in elevation. Generate matched front, rear, top and side views from the same candidate to reveal a fix that works only in perspective. Save a crop mapping in full-image pixel coordinates so the owner can point to an exact place between revisions.
