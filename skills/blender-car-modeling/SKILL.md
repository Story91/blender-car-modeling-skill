---
name: blender-car-modeling
description: Build or refine an editable vehicle in Blender from concept sheets, photographs and measured hardpoints. Use for panel modeling, hood or fender corrections, reflection checks, reference-matched renders and game-ready GLB handoff.
---

# Model a car from reference in Blender

Work in a real Blender scene. Save an editable source at each meaningful stage. When revising an existing car, start from the owner's accepted file and make an overlay marking the exact surface or assembly under revision. Keep a copy for same-camera comparison.

## 1. Establish the reference and package

- Pick a side view for stance and a front or rear three-quarter view for character. Record which source controls each disputed detail. Mark uncertain areas, including the hidden side of a single perspective image. Read [reference setup](references/reference-and-camera.md) before tracing a perspective board.
- Record the units, ground, forward axis, wheelbase, front and rear track, tyre radii, body dimensions and the origin the downstream game or renderer expects. Place four independently selectable wheels at their actual pivots. Check side, front and top before spending time on the lamps.
- On a replacement vehicle, copy the accepted wheel transforms, names, material roles, badges and attachment points. Decide which measurements tolerate styling changes. Match a game vehicle's mechanical hardpoints to its supplied data.

## 2. Establish the shape with a small control mesh

Build the side silhouette, plan outline, axle-height section and a handful of transverse sections through the nose, wheels, windscreen, roof peak and tail. Connect the sections into a broad reference surface. Work symmetrically while the drawings support it. Check shoulder height, greenhouse width, wheel coverage and overhangs from two views before adding seams.

Mark each major styling line with endpoints on known landmarks. Follow its direction using longitudinal edge loops or guide curves. Add a section only to control a specific change of curvature. Keep a hidden guide surface if detailed lamp holes or seams will otherwise compromise the highlight flow.

## 3. Make the mechanical panels

Separate the hood, left front fender and right front fender into independent objects where the vehicle has three physical panels. Give each a perimeter, a visible edge radius and enough return or inner skin for the intended camera. Set the gap in model units. Recess the gutter behind it. Keep the body visible beneath the hood appropriate to the closed or open state requested.

Check the clearance in cross sections perpendicular to the curved seam at the nose, mid-length and cowl. Select and hide each finished panel in turn. Watch for duplicated faces and thin wedges above the headlight. Use [panel construction and diagnosis](references/panels-and-paint.md) when a front corner pinches or the bonnet looks dented.

## 4. Build the parts that give the car its identity

Model each rim, lamp recess, intake and bumper using its thickness and relation to the surrounding panel. A pair of LEDs in one dark pocket needs a shared cavity, a backing, and two visible strips. Follow wheel arches around the tyre envelope. Revisit a front or rear three-quarter view after each operation. Place signed-off logos on the visible surface with stable UVs or a decal mesh, positioned with a small controlled offset.

Read [vehicle assemblies](references/vehicle-assemblies.md) for wheel clearance, greenhouse sections, door and rear-quarter construction, intake depth and runtime delivery.

## 5. Read the surface in light

Render neutral clay first to check proportions. Switch to a reflective test finish and move a long strip light across the side, hood and wheel arches. Look for abrupt kinks inside a panel, reflected stripes reversing direction across a row of vertices, and a black wedge that grows towards one end of a seam. Compare the same geometry under both lights. Change the control points when the kink also appears in an actual cross section. Check split normals, sharp edges and modifier order when the physical section is smooth.

## 6. Compare the result with the owner's sheet

Lock the review camera, focal length, target, framing, exposure and image crop. Show the supplied concept beside the rendered export. For a localized repair, also show the previous model and candidate under identical light. Include a full vehicle view and a tight crop of the actual complaint. A change of camera or lighting belongs in a separate inspection view.

## 7. Export and re-import

Write the GLB with its named mesh nodes, expected pivot hierarchy, evaluated render geometry and embedded textures. Re-import that exact file into an empty scene. Verify separate panels, four individual wheels, tyre radius, track, wheelbase, dimensions, materials, lamps and badges. Check the reflection through the target renderer when available. Rebuild each comparison from the exact delivered revision.

### Included Blender tools

- Run the [three-stage panel exercise](scripts/panel_exercise.py) to practice the wheel package, guide surface and finished panel split on an original teaching model. Its measurements are in [exercise-spec.json](references/exercise-spec.json).
- Run [render_views.py](scripts/render_views.py) on a GLB to produce six orthographic elevations, two orthographic three-quarter views and a labeled one-scale board. Reuse the same explicit horizontal span when comparing revisions.
- Run [audit_vehicle.py](scripts/audit_vehicle.py) with a spec that names the vehicle's actual panel and wheel nodes. A passing audit covers part identities, wheel axes and world-space measurements. Inspect application-specific parent and child relationships in the Outliner, and examine the selected surface areas visually.
- Run [inspect_finish.py](scripts/inspect_finish.py) with the spec and an exact paint material name to compare the delivered finish with a reflective diagnostic finish, then see the three panel meshes lifted apart.
