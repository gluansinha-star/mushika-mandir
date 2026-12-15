// Content + art direction data for Mushika Mandir.
// Three.js world coordinates are (x, up, -blenderY).

export const INTRO = {
  eyebrow: 'Mushika Mandir · A sanctuary in Blender',
  titleA: 'The ',
  titleEm: 'Mouse',
  titleB: 'Cathedral',
  copy:
    'An Indo-European temple where the smallest creature is worshipped as a god — raised in Blender, stone by procedural stone.',
  meta: '66.6 m finial · 59 living pilgrims · 24 golden mice',
};

export const CHAPTERS = [
  {
    id: 'arrival',
    num: '01',
    label: 'Arrival',
    title: 'Arrival at the tank',
    text:
      'A torana gate, a sheet of still water, and a ribbed copper dome rising beyond the causeway. The whole sanctuary, seen for the first time.',
    pos: [-34, 41, 143],
    target: [-13, 22, 26],
    fov: 37,
  },
  {
    id: 'causeway',
    num: '02',
    label: 'Causeway',
    title: 'The Processional Way',
    text:
      'Ten lamps, eight inlaid roundels and a procession of mice with somewhere important to be. Walk the causeway between the lotus pads.',
    pos: [-13, 13, 95],
    target: [0, 10, 40],
    fov: 50,
  },
  {
    id: 'darshan',
    num: '03',
    label: 'Darshan',
    title: 'Darshan of the Mouse God',
    text:
      'Through the great pointed arch: Mushika Bhagwan, four-armed and golden, seated on a lotus beneath a sunburst halo. Darshan is the blessing of seeing and being seen.',
    pos: [-5.0, 12.0, 19.0],
    target: [-4.0, 13.3, -10.0],
    fov: 36,
  },
  {
    id: 'rose',
    num: '04',
    label: 'Rose Window',
    title: 'The Rose Window',
    text:
      'Twelve petals of ruby, amber, teal and lapis wheel around a golden mouse. Cathedral tracery, Indian colour — the wheel is both a rose and a lotus.',
    pos: [4.2, 24.8, 29],
    target: [0, 29.5, 1.6],
    fov: 26,
  },
  {
    id: 'court',
    num: '05',
    label: 'The Court',
    title: "The Pilgrims' Court",
    text:
      'Around a lotus rangoli, whiskers twitch. Some carry modaks, some marigolds; none of them seem to be in a hurry.',
    pos: [-6.2, 8.4, 25],
    target: [0.8, 8.8, 8.8],
    fov: 38,
  },
  {
    id: 'aerial',
    num: '06',
    label: 'Aerial',
    title: 'The Skyline',
    text:
      'Curvilinear shikharas and a European dome; Gothic pinnacles, Mughal-flavoured chhatris, copper roofs and cypress parterres. Two traditions, one silhouette.',
    pos: [-74, 82, 104],
    target: [0, 22, 6],
    fov: 37,
  },
];

export const HOTSPOTS = [
  {
    id: 'idol',
    label: 'Mushika Bhagwan',
    kicker: 'The deity',
    title: 'The golden mouse god',
    text:
      'Mushika Bhagwan sits on a 26-petal lotus, a pleated modak in one lower paw and the other raised in abhaya mudra — the gesture of fearlessness. The upper arms carry a lotus and a discus.',
    pos: [0, 20.4, -9.4],
    chapter: 'darshan',
  },
  {
    id: 'rose',
    label: 'Rose Window',
    kicker: 'The cathedral eye',
    title: 'A rose that is also a lotus',
    text:
      'Twelve petals of stained glass turn around a twelve-spoked golden wheel, with a small gold mouse enthroned at the hub. European rose-window tracery, re-imagined in ruby, amber and lapis.',
    pos: [2.6, 31.1, 1.8],
    chapter: 'rose',
  },
  {
    id: 'lamps',
    label: 'Deepastambha',
    kicker: 'The lamp towers',
    title: 'Pillars of fire',
    text:
      'Two octagonal lamp towers carry tiers of brass bowls and flames at the edge of the courtyard. Every flame is real geometry with an emissive material — and at moonrise they do most of the lighting.',
    pos: [-12.0, 19.6, 13.2],
    chapter: 'court',
  },
  {
    id: 'pilgrim',
    label: "A pilgrim's offering",
    kicker: 'On the causeway',
    title: 'Saffron scarf, one modak',
    text:
      'Fifty-nine stylised mice live in the complex: walking the causeway, bowing at the rangoli, crowding the two wayside shrines. This one, in a saffron scarf, is carrying a sweet toward the sanctum.',
    pos: [-1.65, 2.25, 44.8],
    chapter: 'causeway',
  },
  {
    id: 'dome',
    label: 'Copper Dome',
    kicker: 'Above the crossing',
    title: 'Verdigris and gold',
    text:
      'Sixteen gilded ribs climb the copper dome to a glowing lantern, a golden cupola and a tall kalasha finial. From the tank rim to the tip of the spire, the temple measures 66.6 metres.',
    pos: [0, 56.5, -13.5],
    chapter: 'aerial',
  },
];

export const LOOKS = {
  golden: {
    exposure: 1.0,
    envIntensity: 0.5,
    fog: { color: '#d97d62', near: 105, far: 325 },
    sky: { top: '#081a56', mid: '#3c3a8f', horizon: '#ff8f63', glow: '#ff6f3a' },
    stars: 0.0,
    light: { color: '#ffd2a4', intensity: 3.2, dir: [-0.56, 0.145, 0.815] },
    hemi: { sky: '#a8b8ff', ground: '#5b4137', intensity: 0.58 },
    bloom: { strength: 0.14, radius: 0.42, threshold: 1.7 },
    glass: 0.72,
    flame: 0.9,
    glint: 0.8,
    point: 0.9,
    water: '#0c2f3a',
    saturation: 1.08,
    vignette: 0.24,
  },
  moon: {
    exposure: 1.04,
    envIntensity: 0.22,
    fog: { color: '#16233f', near: 100, far: 315 },
    sky: { top: '#030a20', mid: '#0c1c4a', horizon: '#2a3a6a', glow: '#3a4675' },
    stars: 1.0,
    light: { color: '#b9cbff', intensity: 1.05, dir: [0.42, 0.43, 0.80] },
    hemi: { sky: '#435ea8', ground: '#131726', intensity: 0.3 },
    bloom: { strength: 0.22, radius: 0.5, threshold: 1.6 },
    glass: 1.35,
    flame: 1.15,
    glint: 1.25,
    point: 1.55,
    water: '#071b28',
    saturation: 1.02,
    vignette: 0.32,
  },
};

export const SKY_CONST = {
  sunDir: [-0.58, 0.085, 0.81],
  moonDir: [0.42, 0.43, 0.80],
  moonColor: '#e4ecff',
};
