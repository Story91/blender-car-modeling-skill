# Blender Car Modeling Skill

Build a measured, editable car from concept sheets in Blender. Work from wheel centers and guide sections to individual body panels, then inspect the actual exported GLB in the same camera as the source. The skill includes a three-stage modeling exercise, review cameras and a dimensional audit. It runs locally with Blender and its bundled Python.

![Frutellina reference sheet with front three-quarter, side and rear three-quarter design views](examples/frutellina/01-design-board.jpg)

## From concept sheet to car

| Stage | Work in Blender | What to review |
| --- | --- | --- |
| 1. Reference and wheel package | Set metres and axes. Mark the wheel centers, contact patches, roof and lamp ends. Place four wheels at their own pivots. | Side and front scale, wheelbase, track and tyre radius |
| 2. Main surfaces | Build longitudinal guides for the hood and shoulders. Fit sections at the nose, axle, windscreen, roof and tail. | Silhouette from above and in profile, then a matching three-quarter camera |
| 3. Serviceable body panels | Trim an independent hood and two front fenders, then turn their edges inward. Allow real clearance around the arch, lamp and bumper. | Hide each object in isolation, section the joint, check for two skins sharing the same space |
| 4. Identity and finish | Build the lamp cavity, bumper return, spokes, glass and badges. Assign paint by panel, lay out UVs for graphics and test a clear-coated finish. | Reflection movement, edge radius, readable signs and lamp pockets |
| 5. Export and compare | Export a GLB, import it into a clean scene and lock the camera to the sheet. | Named parts, pivots, dimensions and highlights on the delivered mesh |

![Eight orthographic review views of the exported Frutellina at one scale](examples/frutellina/02-eight-views.jpg)

## Case study · Julia Frutellina

The concept has a low nose, two long hood lines and narrow headlamps. In an early mesh a dark wedge appeared along the far fender and a small triangular dent formed above the near lamp. Rotating a strip light made both visible. Looking end-on through the mesh exposed a fender surface that folded back over a very short distance at the bumper.

The repair preserved the wheel package, lower intake and splitter. The sheet metal at the outer lamp ends was refitted. The hood and the two fenders became individual mesh objects with their own outer edges. The following study pairs the original design with the resulting GLB and shows the hood and fenders lifted apart for inspection.

![Concept and model in a matched front three-quarter camera, plus separate hood and front fenders](examples/frutellina/03-panel-study.jpg)

![Two close-ups from the same camera comparing the earlier and revised fender edges](examples/frutellina/04-corner-comparison.jpg)

The finished geometry can carry a different color without repainting a texture. The temporary glossy test finish below makes small changes in the curvature easier to see. The skill explains how to distinguish a surface dent from a split-normal or UV problem.

![A glossy strip-light test on the hood and front fenders](examples/frutellina/05-gloss-study.jpg)

## Try it in Blender

![One teaching car in three steps, from wheel centers to reference surfaces and separate panels](examples/practice/three-stages.jpg)

Use a recent Blender with the bundled glTF importer and exporter. The workflow was tested with Blender 5.3. Replace `blender` with the path to your Blender executable if it is not on your PATH. These commands run from the repository root. The exercise is an original simplified coupe with its own dimensions. It can be rebuilt without the case-study car or any downloaded model.

```sh
blender -b --factory-startup --python-exit-code 1 -P skills/blender-car-modeling/scripts/panel_exercise.py -- build --stage layout
blender -b --factory-startup --python-exit-code 1 -P skills/blender-car-modeling/scripts/panel_exercise.py -- build --stage surfaces
blender -b --factory-startup --python-exit-code 1 -P skills/blender-car-modeling/scripts/panel_exercise.py -- build --stage panels
```

In Windows PowerShell, invoke a quoted executable path with the call operator. This example uses Blender 5.3 in its usual location.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b --factory-startup --python-exit-code 1 -P skills/blender-car-modeling/scripts/panel_exercise.py -- build --stage panels
```

Open `build/layout.blend` to inspect the wheel package, `build/surfaces.blend` for the guide body, and `build/panels.blend` for the panel split. With the pointer in the 3D viewport, press Home to frame all objects. Use Z → Material Preview to examine the paint. Select `Hood`, `Fender.L` and `Fender.R` in the Outliner. Move or hide the hood temporarily and inspect its perimeter. All three stages also write GLB files.

```sh
blender -b --factory-startup --python-exit-code 1 -P skills/blender-car-modeling/scripts/render_views.py -- build/panels.glb build/views --title "Panel exercise"
blender -b --factory-startup --python-exit-code 1 -P skills/blender-car-modeling/scripts/audit_vehicle.py -- --input build/panels.glb --spec skills/blender-car-modeling/references/exercise-spec.json --output build/audit.json
blender -b --factory-startup --python-exit-code 1 -P skills/blender-car-modeling/scripts/inspect_finish.py -- build/panels.glb skills/blender-car-modeling/references/exercise-spec.json build/finish --material "Satin mineral blue"
```

Open `build/views/views.svg` for a labeled board with embedded images. The finish study frames the front of the car under fixed lights, switches from the delivered material to a temporary blue glossy finish, then shows the three separate panels in an exploded view. For a moving-highlight test, orbit a long area light across the car in the editable scene. The audit reads the re-imported GLB and reports the wheel pivots, axes, tyre radii, body measurements and panel identities. Use a spec with your own node names and dimensions for another vehicle.

## Use with an agent

Copy the folder `skills/blender-car-modeling` into the agent's skills directory, preserving its subfolders. For a personal Codex install, use `~/.codex/skills/blender-car-modeling` or `%USERPROFILE%\.codex\skills\blender-car-modeling`. The scripts can also be used directly in Blender without an agent.

> Use $blender-car-modeling with my front, side and rear concept sheets. Put the wheels at the supplied hardpoints. Show the blockout from the matched camera, then build the hood and fenders as separate panels. Re-open the exported GLB and compare it with the sheet.

Read the [skill](skills/blender-car-modeling/SKILL.md), [reference and camera guide](skills/blender-car-modeling/references/reference-and-camera.md), and [panel and paint guide](skills/blender-car-modeling/references/panels-and-paint.md).

## License and credits

The skill, documentation, scripts and original practice model are available free under the [MIT License](LICENSE). The Frutellina concept, vehicle design, badges and case-study images are displayed as project examples under their [separate artwork notice](examples/frutellina/NOTICE.md). The exercise uses its own geometry.
