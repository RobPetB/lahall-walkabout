# Lahäll Walkabout

Explorable 3D model of Lahäll (Täby, Sweden): real terrain, buildings, streets, traffic, people, street furniture.

- `lahall.html` + `world.json` — the published page (fragment; needs three.js r128 from cdnjs). Earlier versions are in `versions/`.
- `tools/build.py` — builds `world.json` from `data/` (run from `tools/`: `python3 build.py`). Needs shapely, numpy.
- `tools/fetch.py` — Overture Maps fetch (S3, pyarrow). `tools/dem.py` — terrain tiles. `tools/addr.py` — Daylight OSM address scan (the `way` scan takes ~80 min; results are in `data/addr_way.jsonl`).
- `tools/shot*.js` — Playwright checks (need `npm i three@0.128.0 playwright`; serve a wrapped copy of the page from `test/`).
- `tools/bsec.js`, `traffic.js`, `furn.js` — source snippets already merged into `lahall.html`.

Data: © OpenStreetMap contributors via Overture Maps / Daylight; elevation from Mapzen terrain tiles.

## Larger area (3.8 x 3.4 km)
Source data for the larger extent is in `data2/`. Rebuild with:
`cd tools && LX=1900 LZ=1700 LD=../data2/ python3 build.py` (terrain: same variables with `dem.py`; fetch: `fetchall.sh`; addresses: `addr2.py node 3`, `addr2.py way 6`).
`world.small.json` is the last world file for the original 2.1 x 2.3 km extent.

## Standalone copy (GitHub Pages)
`docs/` holds a self-contained copy of the page (`index.html` + `world.json`) for GitHub Pages:
Settings → Pages → Source "Deploy from a branch", branch `main`, folder `/docs`.
After changing `lahall.html` or `world.json`, run `tools/make_site.sh` and commit `docs/`.
Unlike the Claude artifact, this copy can reach the Open-Meteo weather service, so the Live button also syncs the weather.

## Route planner
The Route button plans a trip between two addresses, streets or places, on foot, by car, by bike, or by train with walking at each end, and can play the trip back. Routing runs in the browser on the same road graph the traffic uses. Car trips to the Enebyberg/Ekeby corner in the south-west fail by design: those streets only connect to the rest by roads outside the mapped area.

## Buildings the map lacks
The open map misses some buildings. `data2/found.json` adds the ones the 2021 laser scan shows standing free of every mapped footprint, and that the 2025 photo confirms (20 of 92 candidates; bridges, platform roofs, buildings since pulled down and halves of houses whose mapped outline is merely displaced were dropped by eye).
- `tools/laser_returns.py` counts single-return and multi-return pulses per square metre (roofs give one echo, trees several).
- `tools/found_detect.py` lists the candidates; `tools/found.py` grows an outline for the accepted ones (the list `ACC` in it). Both hold paths from the machine they were run on, and must be given a world built without `found.json`.
- `build.py` reads `found.json` like any other building; heights and roofs come from the scan. Run the aerial-photo steps again afterwards, since the building list changes.
Not covered: anything built after 2021, and the many mapped outlines that sit a few metres off their house. Lantmäteriet's own building register (STAC `stac-vektor`, collection `byggnader`) would fix both; it needs the product switched on for the Geotorget account.

## My position
The "My position" button draws the device's own GPS position in the model and can follow it. It uses the browser's geolocation, only after the button is pressed and the browser's question is answered. The position is used on that screen only: it is not sent anywhere and not stored. It may be blocked where the page is shown embedded in another page.

## House numbers the map lacks
The open map has a number for about one house in six. `build.py` fills in what it can: along a street the numbers run in order, odd on one side and even on the other, so a number missing between two known ones is given to a house standing there without an address (kind 2 when the count of houses fits the count of missing numbers exactly, kind 3 when it is placed by distance). Search shows these as "Address, estimated". Streets with fewer than two known numbers get nothing. `data2/addr_read.json` holds numbers read by hand, house by house, from a map image a resident supplied (130 houses around Skogsvägen and Kvarntorpsvägen); they count as known. They must not be copied into OpenStreetMap, which does not accept such sources. `data2/addr_ranges.json` holds what residents know about a street (first and last number, or the first odd and even number counted from a junction, and which side is odd); the ends are then used as extra known numbers. Lantmäteriet's own address register is not open to a private project like this one (application refused, December 2026).

## Laser data (Lantmäteriet)
Terrain, building heights, roof shapes and trees come from Lantmäteriet's open laser scans (product "Laserdata Nedladdning, skog", CC BY 4.0, scanned 2021).
- Tile list: STAC API `https://api.lantmateriet.se/stac-hojd/v1`, collection `dsm-skoglig-copc`; the files on `dl1.lantmateriet.se` need a free Geotorget login (HTTP basic auth).
- `tools/laser_grid.py <dir with .laz> data2/laser.npz` rasterises the point clouds onto the model's grid (needs `laspy`, `lazrs`, `scipy`).
- `build.py` uses `data2/laser.npz` when it is there; without it, heights, roofs and trees fall back to estimates. The .laz tiles (about 1 GB) and `laser.npz` (69 MB) are not in the repository.

## Timetables
The train and the buses run by the real clock, so every viewer sees them in the same place.
- Train: Roslagsbanan line 29 on SL's real timetable (valid 13 December 2026 – 24 June 2027), weekdays and weekends, both directions, for Lahäll, Näsby allé and Näsbypark. Swedish public holidays in that period run the weekend timetable. No live delays or cancellations.
- Buses: the 58 mapped stops are real, with their real names. The four lines (A–D) joining them are invented, because real routes are not in the open map: each is the driving route between two far-apart stops, calling at every stop it passes, with a bus about every ten minutes.
The route planner uses these timetables for departure, wait and arrival times. It plans one ride with a walk at each end; it does not change between lines.

## Aerial photo

The ground is Lantmäteriet's orthophoto from 31 May 2025 (0.16 m at source). `tools/orto.py` reads it over HTTP and lays it on the local grid, `tools/orto_tiles.py` cuts it into `docs/orto/` (one overview, 36 squares at 0.64 m, 132 at 0.32 m, loaded as you move), and `tools/roofs.py` reads a roof colour for each building into `data2/roofs.json`. Downloading needs a Geotorget account with the product Ortofoto Nedladdning. Settings has a Ground switch between the photo and the drawn map.

The photo is worked over before it is cut, in this order (each step is one script in `tools/`):

1. `lean.py` measures how far each roof is pushed sideways in the photo (it is rectified to the ground, so roofs lean: about 5 m for the eight-storey blocks, under 1 m for most houses).
2. `trueortho.py` paints the leaning roofs out of the ground photo and packs every roof's own picture into `docs/orto/roofs.jpg`; the page maps it onto the roof meshes. `data2/roofatlas.json` says where each roof sits in it, and is tied to the order of buildings in `world.json`: run steps 1–2 again after anything changes that list.
3. `shade.py` lifts the photo's baked-in shadows where they fall on hard ground, and writes what is green (from the near-infrared band, `OBANDS=4 orto.py`) for the drawn map (`docs/orto/green.png`).
4. `orto_tiles.py` cuts the result; `roofs.jpg`, `outer.jpg` and `green.png` are copied in afterwards, since it clears the folder.

`docs/orto/outer.jpg` is a coarse photo of the 12 km around (`OXW=6000 OZW=6000 orto.py outer.npy 2.56`). In winter the photo stays, under a layer of snow.

## Sun and shade

The Sun button measures direct sun at one spot. Put the white ring on a terrace, a lawn or a roof and measure: the panel shows hours of sun per day for the 15th of each month, and when in the day the spot is lit. Picking a month also moves the model's sun to that date, so the cast shadows match.

The sun's path is computed for Täby (declination and equation of time, summer time April to October). A spot is in shade when terrain, a building or a tree stands between it and the sun. Buildings count as blocks up to half their roof rise, trees as cones and balls, and leafy trees cast no shade from November to March. Clear sky is assumed. Read the result to the nearest half hour at best.

## The past

The Past button lays an older aerial photo on the ground: 1958, 1971, 1995, 2005 or 2015. Today's streets, houses and trees are hidden by default, so the land shows as it was; a button puts them back for comparing. The terrain keeps today's shape.

The photos are Lantmäteriet's orthophotos, fetched with `tools/orto.py` (set `OCOLL` to the collection, for example `orto-historiska-1940-1959`) at 0.64 m and cut by `tools/orto_years.py` into `docs/orto/yYEAR/`. The three oldest are black and white. For 1995 and 2005 the source gives only the year, not the day.

## Home before dark

The Game button starts a small game. You get off the train at Lahäll station at sunset and walk home, to a random address or one you type, while seventy of the dead patrol the streets between. There is nothing to shoot with. You sneak (C), run while your breath lasts (Shift), put a house between you and them, pick up one of two bikes, or take the train (E to board and get off). The train shuttles between Lahäll, Näsby allé and Näsbypark on the game's own clock; nothing reaches you on board, but its arrival draws the dead within 75 m to the platform.

They hear you by how fast you move and see about fifty metres at dusk, thirty in the dark, when they also get faster than a walk. Houses block their sight; hedges and trees do not. An address you type stays in the page and is not saved or sent anywhere.

