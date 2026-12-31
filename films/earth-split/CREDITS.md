# Credits and licences

**What If Earth Split in Half?** A hypothetical scenario. 44.5 s, 1080x1920, 24 fps.

| Part | Source | Licence |
|---|---|---|
| Earth surface | NASA Earth Observatory, Blue Marble Next Generation (July 2004), via npm `@sundownreel/mcp-geodata` 0.1.0 | NASA imagery, free to use with acknowledgement; NASA does not endorse this film |
| Clouds | `three-globe` 2.45.7 and `earth-visualization` 1.1.0 (npm) | MIT |
| Land/ocean mask, topography | `earth-visualization` 1.1.0 (npm) | MIT |
| City lights | `globe-threejs` 3.0.1 (npm) | MIT |
| Moon surface | Solar System Scope, 2k Moon texture (solarsystemscope.com/textures), via npm `satviz` 0.5.1. Colours graded | CC BY 4.0, attribution required |
| Typefaces | Barlow, Barlow Condensed, The Barlow Project Authors | SIL Open Font License 1.1 (`fonts/OFL-Barlow.txt`) |
| Narration | ElevenLabs, voice "David - Deep, Cinematic, Documentary" (AI-generated voice) | Terms of the ElevenLabs account it was made with |
| Music, most sound effects | ElevenLabs Music and Sound Effects (AI-generated) | Terms of the ElevenLabs account they were made with |
| Whooshes | `core/audio/sfx.py` of the Lemo-Opuscar library | See the library's LICENSE |
| Rendering | Blender 5.0.1 (Cycles) | GPL; does not apply to rendered output |

The fractures, rock, magma, cores, debris, gas, embers and stars are procedural, made for this film.

## Science notes

- `physics_check.py` holds the numbers. Moving the two halves apart to infinity takes about 1.0 x 10^32 J, about 3.1 days of the Sun's total output. Halves at rest with a gap of 0.5 to 2 Earth radii fall back together in 18 to 65 minutes.
- Layer depths and temperatures are standard textbook (PREM-like) values: mantle 35-2,890 km, outer core 2,890-5,150 km, inner core 5,150-6,371 km at about 5,200 C.
- Exaggerated for the picture: crack width, glow brightness, debris size, atmosphere thickness, and speed. The liquid core would not hold its shape in the open, and the real planet would not come apart this neatly.
