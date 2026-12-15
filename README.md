# Mushika Mandir — The Mouse Cathedral

**An Indo-European temple where the mouse is worshipped as a god.**
Modelled, lit and exported entirely from Python inside **Blender 5.2**, then presented as an explorable real-time monument on the web.

[**Enter the live 3D experience →**](https://gluansinha-star.github.io/mushika-mandir/)

[Download the Blender scene](docs/assets/mushika-mandir.blend) · [Download the web GLB](docs/assets/mushika-mandir.glb) · [Read the build script](blender/build_temple.py)

![Mushika Mandir — hero render](docs/assets/previews/hero.jpg)

---

## The idea

In Indian tradition the mouse is **Mushika**, the mount and companion of Ganesha. At the Karni Mata temple in Rajasthan, rats are protected and fed by pilgrims. Mushika Mandir takes that affection one step further: here the mouse does not carry a god — it *is* the god.

The architecture folds two traditions into one silhouette:

| From India | From Europe |
| --- | --- |
| Curvilinear **shikharas** with fluted amalakas and gold kalashas | Verdigris **copper dome** with 16 gilded ribs, lantern and cupola |
| **Chhatri** pavilions and a **torana** gateway crowned with a dome | **Rose windows**, pointed lancets and stained glass |
| **Stepwell tank**, ghats and a **lotus rangoli** set in stone | Two-centred **Gothic arches** and clustered pilasters |
| **Deepastambha** lamp towers, marigold garlands, modaks | Classical pediment, dentils, cornices and spire pinnacles |
| A four-armed **mouse deity** on a 26-petal lotus | Cypress-lined parterres and steep copper roofs |

![Darshan of the Mouse God — Cycles render](docs/assets/previews/idol.jpg)

## What was built

| | |
| --- | --- |
| **Height** | 66.6 m from tank rim to kalasha finial |
| **Plan** | 69.2 m plinth; 117 m from torana gate to the rear pinnacles |
| **Objects** | 2,299 in the `.blend`; 2,264 static objects fused into one mesh for the web |
| **Geometry** | 633,716 triangles; 64 material primitives; 2.38 MB mesh-opt compressed GLB |
| **Mice** | 59 stylised pilgrims + 24 golden cult mice |
| **Materials** | 75 in Blender / 68 exported — **zero image textures**, all flat PBR colour plus geometry |
| **Lighting** | Cycles study renders (72 samples, AgX) + a matching real-time rig in Three.js |

### Inside the Blender scene

- **Sanctum** — a deep open hall behind the great two-centred arch. **Mushika Bhagwan** sits on a two-ring lotus pedestal, holding a pleated modak in one lower paw, the other raised in abhaya mudra, with a chakra and lotus in the upper arms. A sunburst **prabhavali** halo, marigold mala, crown, earrings and gem necklaces complete the idol.
- **Facade** — layered gold / red sandstone / cream arch bands, pier lancets, 12-petal rose window with a golden mouse enthroned at its hub, gold inscription set in Palatino, pediment medallion with rays and a second golden mouse, and twin Gothic pinnacles.
- **Dome** — 16-bay drum with lancet windows and engaged columns, ribbed verdigris shell, glowing lantern, golden cupola and kalasha.
- **Shikharas** — two 50 m towers with 11 curvilinear tiers, corner and central ribs, amalaka, kalasha and silk flags. Each has front and outer-side niches with glass, lamps and a golden mouse.
- **Wings** — chapel-like halls with stained-glass lancets on three sides, pilasters and buttresses, copper gable roofs with seams, rose windows, and four ridge chhatris.
- **Grounds** — vitrified court with a 16-petal stone rangoli, two lamp towers with 4 + 18 flames each, two domed mouse shrines, a mirrored tank with ghats and lotus pads, floating diyas, a causeway of 8 roundels and 10 lamp posts, the torana gateway with marigold garland, four cypress-lined marigold parterres and 24 cypresses.
- **Pilgrims** — sitting, bowing and walking mouse meshes generated once and instanced along the causeway, stairs, courtyard, shrines and sanctum threshold.

![The Pilgrims' Court — Cycles render](docs/assets/previews/court.jpg)

## The web viewer

The site in [`docs/`](docs/) is a static single-page Three.js app (r187) bundled with esbuild.

- **Six viewpoints** — Arrival, Causeway, Darshan, Rose Window, The Court, Aerial — with eased camera flights. Portrait phones get dedicated pulled-back framings and wider lenses.
- **Two lighting moods** — *Golden hour* and *Moonlit*. Sky, fog, key light, hemisphere light, nine practical point lights, exposure, bloom, glass emission and flame emission are all interpolated together in real time.
- **Sky without compromise** — the sky dome is art-directed in display colours and then inverted through the same ACES curve as the final grade, so it keeps its saturation while sun, moon and stars still feed the HDR bloom pass. Fog is pre-compensated with the same inverse so the horizon line disappears.
- **Living details** — CPU-friendly vertex ripples and normal ripples on the tank, flickering flames, bobbing diyas, swaying flags, twinkling stars.
- **Five hotspots** — gold diamond markers anchored in 3D space open short field notes; hovering reveals their labels.
- **Field notes drawer** — the story, style fusion, build pipeline, and downloads of the `.blend` and `.glb`.
- **Accessible + responsive** — keyboard chapter navigation (`←`/`→`, `1`–`6`), `N` for night mode, `F` for fullscreen, focus-trapped drawer, skip link, reduced-motion handling, mobile layout.

### Run it locally

```powershell
cd web
npm install
npm run build      # bundles src/main.js -> ../docs/app.js and copies html/css/blend
npm run serve      # http://localhost:4173
```

## Rebuilding from Blender

Requires **Blender 5.2** (tested on 5.2.2 LTS) and Node 20+.

```powershell
# 1. Build the scene procedurally, light & light it, save blender/mushika_mandir.blend
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b --factory-startup `
  --python blender/build_temple.py

# 2. Fuse static geometry, keep water/flags/diyas separate, export raw GLB
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b --factory-startup `
  --python blender/export_glb.py

# 3. Compress with glTF-Transform (meshopt) and rebuild the site
cd web
npm run optimize:glb
npm run build

# Optional: final Cycles study renders (72 samples, 1600 x 1000)
& 'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe' -b blender/mushika_mandir.blend `
  --python blender/render_final.py -- Camera_Hero Camera_Facade Camera_Idol Camera_Court Camera_Rose Camera_Tank
```

The whole model is generated from code: `mushika_lib.py` (geometry, materials, arches, lathe/tube/MB builders), `mushika_mice.py` (parametric mouse meshes), `mushika_idol.py` (deity, throne, halo) and `build_temple.py` (every scene section, lighting and cameras). One build takes roughly two seconds; no external models, textures, HDRIs or stock assets are used.

## Project layout

```text
blender/
  build_temple.py       Scene generation: grounds, facade, dome, shikharas, wings, court, gate, gardens, pilgrims, lights, cameras
  mushika_lib.py        Materials + mesh primitives, MB multi-material builder, arch + window helpers
  mushika_mice.py       Pilgrim mouse meshes (sit / walk) + golden cult mouse
  mushika_idol.py       Mushika Bhagwan, lotus throne, marigold garland, chakras, prabhavali
  export_glb.py         Joins 2,264 static objects, exports build/mushika-raw.glb
  render_final.py       Cycles preview renderer
  mushika_mandir.blend  Editable Blender scene (collections, lights, 8 cameras); copied to docs/assets/ by the web build
web/
  src/main.js           Three.js scene, loading, camera choreography, lighting modes, UI logic
  src/data.js           Chapters, hotspots, lighting looks, sky constants
  src/style.css         Editorial UI, drawer, loader, responsive layout
  index.html            Markup + field-notes copy
  build.mjs             esbuild bundle + copy to docs/
  serve.mjs             Tiny local static server
  qa*.mjs               Playwright QA scripts (screenshots, link checks, FPS probe)
docs/                   Deployable static site (GitHub Pages source)
  index.html, app.js, style.css
  assets/mushika-mandir.glb / .blend
  assets/fonts/*        Self-hosted Instrument Serif, Instrument Sans, DM Mono (SIL OFL)
  assets/previews/*     Cycles study renders
  assets/preview.jpg    Social / README hero image
renders/                Final Cycles renders (PNG) + local QA captures
```

## Deployment

The site is deployed with **GitHub Pages** from the `docs/` folder of the `main` branch:

**https://gluansinha-star.github.io/mushika-mandir/**

Push a new build with `cd web && npm run build`, commit `docs/`, and Pages updates automatically.

## Notes

- *Mushika Mandir is a fictional fantasy sanctuary, not a real place of worship.* It is offered as an architectural experiment in fusing Indian and European sacred vocabularies.
- Fonts: [Instrument Serif](https://fonts.google.com/specimen/Instrument+Serif), [Instrument Sans](https://fonts.google.com/specimen/Instrument+Sans) and [DM Mono](https://fonts.google.com/specimen/DM+Mono) are self-hosted under the SIL Open Font License.
- Libraries: [Three.js](https://threejs.org/) r187 (MIT), [glTF-Transform](https://gltf-transform.dev/) (MIT), [esbuild](https://esbuild.github.io/) (MIT), [Playwright](https://playwright.dev/) for QA only.
