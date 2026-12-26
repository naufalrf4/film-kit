# Testing materials as the light changes

Isolate changes in form, material and light. Build a surface viewers can recognize as the camera moves, then choose texture resolution by comparing results at delivery size.

## What makes a material recognizable?

In *look development*, you test color, texture, fiber direction and response to light together. [Disney Animation](https://disneyanimation.com/process/look-development/) shows how artists build surfaces and details such as hair on a model. For a controlled test, keep one broad light, one narrow source and a gray reference object. Rotate the asset first. Then hold it still and rotate the light.

*Physically based rendering* (PBR) uses physical models to estimate interactions with light. A *bidirectional scattering distribution function* (BSDF) describes how a surface redirects incoming light by reflection and transmission. The [Principled BSDF](https://docs.blender.org/manual/en/latest/render/shader_nodes/shader/principled.html) combines several scattering mechanisms in one shader. Matching numeric values across different shaders can still produce different images.

## Reading highlights

- **Microfacets.** Imagine tiny mirrors facing slightly different directions. A wider distribution of orientations generally broadens the highlight. *Roughness* controls this microscopic variation. *Anisotropy* makes the response directional, as on brushed metal. Check the tangent orientation as the object turns. See [microfacet theory](https://www.pbr-book.org/4ed/Reflection_Models/Roughness_Using_Microfacet_Theory).
- **Fresnel and index of refraction (IOR).** The reflected fraction varies with angle of incidence. At a smooth boundary between two nonabsorbing dielectrics, reflectance at normal incidence is `((n₁ − n₂) / (n₁ + n₂))²`. Air at index 1 and glass at 1.5 give about 4% at one interface. Refraction bends the transmitted light. See [Fresnel and Snell's law](https://www.pbr-book.org/4ed/Reflection_Models/Specular_Reflection_and_Transmission).
- **Metallic response.** In a metallic workflow the base color of a pure metal tints its reflections. A thick coat of paint over metal usually behaves as a dielectric. Start with metallic 1 for exposed metal and 0 for paint. Blend where coverage changes or where the material reference supports it.
- **Material depth.** Transmission allows light through. Absorption removes energy along the path, so thick glass edges may look more saturated. *Subsurface scattering* (SSS) lets light scatter beneath the surface and emerge elsewhere. Measure thickness before setting the scattering radius. See [light transport in media](https://www.pbr-book.org/4ed/Light_Transport_II_Volume_Rendering/The_Equation_of_Transfer).

## Connecting maps without changing their meaning

1. Match object scale to the reference. Unwrap UVs for labels, seams and directional patterns. Use a checker to examine stretch and spacing between islands. On static concrete, *triplanar* mapping blends three projections according to surface orientation. Inspect the transitions at corners.
2. Check image encoding. In [glTF 2.0](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#materials), base color RGB uses sRGB. The packed metallic-roughness map stores linear roughness in green and metallic in blue. Separate the channels before passing them to a function that expects separate maps. In Blender, choose `Non-Color` for normals, height, roughness, metallic and masks.
3. Connect color and roughness, then relief. *Bump* derives changes in the shading normal from height variation. A [tangent-space normal map](https://docs.blender.org/manual/en/5.2/render/shader_nodes/displacement/normal_map.html) needs the same UVs used to bake it. Check the direction of the green channel. True displacement moves the surface and requires [enough geometry](modeling.md).
4. Test the same material on a curved form, a sharp corner and the actual asset. Lock exposure, view transform, light size and reference camera. Keep approved swatches for use across shots.

Film Kit's `modules.blender.materials.surface.pbr` accepts separate maps. Use an OpenGL normal map with the active UVs or a height map for bump. Without a normal map, choose UVs or object-space box projection. Use UVs for deforming clothes. World coordinates work for static architecture, but a moving object can appear to slide through the pattern.

## Eight materials under the same lights

| Surface | Cue to inspect | Symptom and correction |
|---|---|---|
| Skin | Pores in close-up and light through the rim of the ear | For a waxy face, check SSS radius units separately from roughness. |
| Hair | A band of highlights following the bend of the strands | For plastic shine, check strand direction and [fiber scattering](https://www.pbr-book.org/4ed/Reflection_Models/Scattering_from_Hair). |
| Cloth | Weave scale, grain direction and sheen at a grazing angle | If the pattern slips at the elbow, test the UVs with the arm bent. |
| Glass | Front reflection, refracted background and tinted edges | For double images, look for overlapping walls and flipped normals. |
| Water | Reflections moving with the ripples and a bottom that reads at the right depth | If it looks like a blue sheet, isolate normals, pool floor color and absorption. |
| Metal | Reflected surroundings, brush direction and bevels | For a black panel, add a bright card for it to reflect. |
| Concrete | Aggregate size, formwork joints and water streaks | If pores look like pebbles, measure the area covered by one tile. |
| Paint | Clear coat and chips exposing the substrate | If the whole panel reflects like metal, separate the paint and metal masks. |

## Hair in rim light

For short hair attached to one bone, `modules.blender.characters.groom.hair` sets up a Cycles fiber shader with melanin pigmentation. `strands` creates tapered hairs between two or more ordered guides. Start each guide at the root and give all guides the same number of points, at least three. Measure radius in meters, set a seed and inspect roots and highlights through a head turn. An unnaturally even hairline can still look like a plastic cap despite fine tips. Fix the scalp boundary and growth direction at the base.

Long hair needs separate tests for secondary motion and collisions. Binding to a single bone makes the hair follow the head rigidly. Test temporal stability against a dark silhouette and a bright background before increasing strand count. [Chiang and colleagues at Disney Animation](https://www.disneyanimation.com/publications/a-practical-and-controllable-hair-and-fur-model-for-production-path-tracing/) describe the scattering theory. The method of distributing strands here is specific to Film Kit.

## Procedural layers and texture budgets

**Wear and coatings.** Separate the underlying material, protective finish and wear history. Hands polish the accessible parts of a brass handle, leaving oxide in recesses. Build contact and runoff masks first, then break up the edges procedurally. A clear coat adds a reflective interface. Account for the energy split when combining shaders. [Burley's *Physically Based Shading at Disney*](https://www.disneyanimation.com/publications/physically-based-shading-at-disney/) explains the reasoning behind material parameters.

**Wet concrete.** Compare dry and wet versions of the platform from a low camera. `modules.blender.materials.surface.wet` uses a world-space procedural pattern. If puddles climb slopes, constrain the mask to low spots and observed drainage paths.

**Texel density.** A 2 m concrete panel occupies half of a 2,048-pixel map. It gets 1,024 texture samples across its width, or 512 texels per meter. If the panel covers 1,300 pixels in the shot, try enlarging its UV island or using a denser map. Compare moving crops from near and far. Doubling both dimensions quadruples the texel count. Measure actual memory use and inspect [texture filtering](https://www.pbr-book.org/4ed/Textures_and_Materials/Image_Texture) before choosing.

## Review the material

- [ ] Keep a material reference, tile dimensions, color space, normal convention, map versions and proof of permission.
- [ ] Compare the controlled lighting with [shot lighting](../technical/lighting-rendering.md) from the front, at a grazing angle and at the closest distance.
- [ ] Include UV seams, highlight edges and fine patterns in a moving clip. Log time and memory for both choices.

Choose the lightest texture set that keeps the material recognizable under both lighting setups. Key details must read at delivery size without crawling patterns, inverted relief or unintended color changes between shots.

Use the glTF specification for channel semantics, the shader manual for node behavior and optics to interpret the result. Keep the Blender version and color configuration with the reference frames. The panel numbers illustrate sample density only.
