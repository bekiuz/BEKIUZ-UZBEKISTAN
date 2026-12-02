# BEKIUZ Uzbekistan — City Life Simulation

This document defines the next gameplay layer for the Java datapack/world. It is a game-system specification, not a claim that these features are already present in the generated world.

## Design goals
- Keep the national terrain layer at 30 m per block; build detailed city/mahalla scenes as separate local layers at 2–3 m per block.
- Use ordinary Minecraft villagers, job-site blocks, golems, animals, minecarts and boats where possible so the first release stays compatible with Vanilla Java.
- Keep civilian life peaceful and readable. Any hostile event is a fictional, non-graphic fantasy event; no real-world tactics or weapons simulation.

## 1. Settlements and districts
Each mapped settlement record should carry: OSM place name, region, settlement type (capital/city/town/village), population band (not an exact census claim), local coordinate bounds, source timestamp, and coverage confidence.
Build order: regional capitals → district centres → towns → villages → mahallas. Keep each settlement as an independently loadable function/structure so the whole country is not loaded at once.

## 2. Residents and jobs
Use named villager roles backed by Vanilla professions:
- farmer: farms and food supply
- fisherman: riverside/market activity
- shepherd and butcher: village livestock economy
- librarian and cartographer: libraries, schools and map services
- cleric: local community service
- mason: construction and repairs
- toolsmith, weaponsmith and armorer: workshops (civilian trade only)
- butcher, leatherworker and fletcher: market stalls
- unemployed/nitwit: residents and visitors

Town services: police-role guards are represented by named iron golems and/or assigned guard NPCs; doctors, teachers, shopkeepers and bus/train staff are represented by named villagers with role labels until custom NPC support is added. Villagers follow normal Minecraft schedules and job-site rules.

## 3. Public buildings and services
Map real OSM building footprints where available, then enrich high-resolution settlement tiles with recognizable building kits:
- shops and bazaars: stalls, counters, market lanes
- schools: classrooms, library, yard
- clinics/hospitals: reception, beds, wards
- police/fire/rescue stations: service buildings and safe-zone points
- parks, mosques/cultural landmarks, sports grounds and community spaces
Use OSM tags as hints, not proof of the building's real-world function. Unmapped buildings must not be invented as factual landmarks.

## 4. Transport
Represent mapped roads, railway lines, stations, airports and bus stops. Initial playable transport:
- roads and parking bays for cars as static builds
- minecart routes for selected rail corridors/stations
- boats only where waterways support them
- bus stops and bus props as builds first; moving buses require a later vehicle implementation
Do not claim working drivable cars or aircraft until an actual vehicle controller exists.

## 5. Regional architecture
Keep the existing 14-region palette profiles as a starting point. Add region-specific rooflines, courtyard plans, gates, ayvons, street furniture, vegetation and market layouts using researched references. Label illustrative templates as design variants, not definitive representations of every local tradition.

## 6. Fictional town events and recovery
A town event may temporarily mark selected buildings as damaged (visual block-state/scoreboard state only). Residents then enter a recovery phase:
1. event ends and the area becomes safe;
2. residents deliver required building materials to a marked depot;
3. mason-role villagers rebuild damaged sections in stages;
4. the building returns to its saved template and the town's repair progress is recorded.

Hostile characters are fictional fantasy raiders/creatures and are kept as a game challenge only. The first implementation should use abstract event triggers and non-graphic effects, not realistic attack instructions or tactical behaviour. Civilian evacuation and recovery take priority over combat.

## Implementation phases
A. Data model and settlement coverage audit.
B. Named NPC roles, job sites and service buildings in one test town.
C. Repair-state prototype for one test building, with a manual reset/rebuild function.
D. Expand the tested kit to regional capitals and selected district centres.
E. Add transport props/routes and only then investigate controllable vehicles.

## Acceptance checks
- Every generated settlement/building has provenance and coverage notes.
- A town can be loaded without loading the national map.
- NPC count is capped per loaded settlement to protect server performance.
- A damaged test building can be restored from its saved template.
- No system is described as implemented until a generated datapack and in-game test prove it.
