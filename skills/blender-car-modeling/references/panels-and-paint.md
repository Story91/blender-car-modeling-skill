# Panel edges, reflections and paint

## Build two surfaces meeting at a shut line

1. Fair a low-density guide over the hood and fender in three dimensions. A row of control points on the fender crown, another above the lamp and several transverse sections establish the turn from top to side. Use a curve network, a subdivision cage or fitted sections according to the source.
2. Define the design's shut line on this guide. A crease and a panel boundary can coincide or run separately. Split independent mesh objects with distinct boundaries. Cut the hood back on one side and the fender back on the other. Take offsets across the local tangent of the seam. An X-only shift gives a narrower gap as a longitudinal seam swings across the nose.
3. Turn both outer edges inward. A short bevel catches the highlight, a return gives the edge depth and an inner skin supports underside shots. A strip beneath the gap can serve as a gutter. Keep its top below both outer skins. Allow intentional mounting faces where appropriate. A second face flush against the paint causes flicker or a shadow that changes with view angle.
4. At the lamp tip, trace a section diagonally and along the car. Look for a face that doubles back across the section over a few millimetres. A small flat triangle can be the visible tip of a longer overlap between bumper and fender. Remove the overlap or move the panel boundary to the physical joint before reshaping the adjoining faces.
5. Check several seam widths with Blender's measure tool or a section through the exported meshes. Inspect both sides at grazing incidence. Use the provided design or a stated provisional gap. In the Frutellina case, a clearance around 3–4 mm was a modeling decision for a game-size coupe.

Put a physical break where the assembly needs it. Within each visually continuous surface, align edge loops with the long curve. Tangent continuity controls the first direction of a reflection, curvature continuity controls how evenly the reflection bends. A hard shut line can interrupt both by design.

## Diagnose the actual symptom

| Observation | Inspection | Typical correction |
| --- | --- | --- |
| Reflection kinks across the hood as a light moves | Check a physical cross section through the crease and its opposite side | Re-fit longitudinal rails and transverse sections, and remove unnecessary closely spaced rows |
| Jagged bright tip or black wedge at one headlight | Hide hood, fender and bumper in turn; inspect outward and inward facing triangles | Give each part its own boundary, remove overlap and round its own return |
| Polygon patches appear on an otherwise smooth section | Inspect face orientation, corner normals and hard edges after the export | Correct winding and split normals, then inspect the triangulated output |
| Logo or livery stretches across the seam | Inspect UV seams, texel density and material assignment on both parts | Unwrap intentionally or use separate decal geometry |
| Paint looks flat in the game | Check the material in the exported GLB, reflected environment, surface roughness and runtime support for clearcoat | Add useful illumination and verify the renderer consumes the authored material |

## Paint and a useful inspection finish

For a uniform painted panel, assign one opaque Principled BSDF material to the exterior faces of each part. Its base color is a constant, so it requires no UV map. UVs are useful for a livery, logos, baked detail or directional textures. Metallic paint can use a metallic base plus a dielectric clear layer. A solid enamel can use low metallic with a clear layer. Keep rubber, lens, grille and paint assignments distinct.

For a temporary glossy inspection pass, try a dark desaturated color, base roughness around 0.25–0.35, a clear-coat weight around 0.6–0.8 and a coat roughness around 0.12–0.20. These are starting settings for studio highlights. Tune for the design and its target lighting. Use two long area lights and view their reflections from above the fender line. Save the neutral and gloss frames separately and identify any temporary material override.

The glTF metallic–roughness model carries the base layer. Clearcoat uses the optional KHR_materials_clearcoat extension. Procedural paint flakes, raytraced effects and arbitrary Blender node groups may require baking or reconstruction in the runtime. Confirm the actual material values in the exported file and look at it with the target environment.

### Further reading

- Blender's mesh separation and Solidify modifier cover independent mesh objects and panel edge thickness. [Separate](https://docs.blender.org/manual/en/latest/modeling/meshes/editing/mesh/separate.html) · [Solidify](https://docs.blender.org/manual/en/latest/modeling/modifiers/generate/solidify.html)
- FreeCAD documents a curve-network method for constructing fair surfaces using profiles and guides. [Gordon surface](https://github.com/FreeCAD/FreeCAD-documentation/blob/main/wiki/Curves_GordonSurface.md)
- SCANOLOGY_3D published a scan of an individual automotive hood. Use its physical proportions and edge treatment as a reference. [The car hood model](https://sketchfab.com/3d-models/the-car-hood-model-4d463bd5d2d64a1088dc310cd2415a64)
- Khronos documents a vehicle glTF conversion and the two-layer clearcoat material. [Car Concept](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/main/Models/CarConcept/README.md) · [Clearcoat specification](https://github.com/KhronosGroup/glTF/tree/main/extensions/2.0/Khronos/KHR_materials_clearcoat)
