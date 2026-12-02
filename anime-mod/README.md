# BEKIUZ Anime Mod — Fabric 1.21.2

## Current gameplay slice
- 20 registered summonable anime guest entities.
- Humanoid 3D biped rig with character-specific idle/pose animations.
- Heroes, mentors and guardians autonomously defend themselves against Minecraft hostile mobs.
- Antagonists use a separate roaming behaviour and are not configured to attack players.
- Gojo: Limitless-inspired visual field; slows and highlights nearby hostile mobs.
- Sukuna and selected antagonists: cursed-aura particles plus temporary weakness/slowness on hostile mobs.
- Sung Jinwoo, Igris and Beru: shadow-style portal aura with temporary mob highlighting/slowness.
- Other heroes: signature-style visual burst.
- NPC interaction dialogue in Uzbek, faction/relationship reactions and a small quest loop.

## Commands
```mcfunction
/anime quest start
/anime quest status
/anime quest claim
/anime ability
```
Start a quest, meet any anime NPC, then claim 10 XP. `/anime ability` activates the nearest anime NPC's signature visual skill.

Summon examples:
```mcfunction
/summon bekiuz_anime:satoru_gojo
/summon bekiuz_anime:ryomen_sukuna
/summon bekiuz_anime:sung_jinwoo
```

## Model and content status
The entities use a real 3D humanoid rig and character-specific pose animation, but currently share the vanilla Steve placeholder texture and base biped geometry. Character-accurate faces, hair, costumes, accessories, unique geometry and authored animation clips remain the next art/content milestone. No copyrighted anime model/texture assets are bundled.

## Build
The GitHub Actions workflow builds the mod JAR for Minecraft Java 1.21.2, Fabric Loader and Java 21.
