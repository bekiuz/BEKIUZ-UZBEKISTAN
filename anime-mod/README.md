# BEKIUZ Anime Mod (Fabric)

This is the first mod-side foundation for the anime NPC system.

## Target
- Minecraft Java Edition 1.21.2
- Fabric Loader 0.16.5+
- Fabric API 0.106.1+1.21.2
- Java 21

## Included in this first vertical slice
- Twenty separately registered summonable NPC entity types, one for each roster profile.
- Humanoid player-style 3D rig with vanilla walk/look animation and a small role-based idle-arm motion.
- Basic wandering, swimming, looking at nearby players and other anime guests.
- Player interaction greetings in Uzbek.
- Profile metadata for series and role (hero, mentor, rival, guardian, antagonist).

## Summon examples
Run these in a Fabric 1.21.2 world with the mod installed:

```mcfunction
/summon bekiuz_anime:satoru_gojo
/summon bekiuz_anime:yuji_itadori
/summon bekiuz_anime:ryomen_sukuna
/summon bekiuz_anime:sung_jinwoo
```

All registered IDs are the profile IDs in `AnimeProfiles.java`.

## Current limitations
- The current rig uses the vanilla Steve texture as a placeholder. Character-specific outfits, hair, faces, accessories and original model geometry are the next art pass.
- Animations are a basic humanoid rig baseline, not signature anime moves.
- NPC relationships currently mean profile-aware greetings and nearby social attention; faction reputation, quests and advanced schedules are not implemented.
- No voice acting, custom combat system, vehicles or imported licensed assets are included.

## Build
The GitHub Actions workflow builds the JAR on pushes to `anime-mod/**` and uploads it as the `bekiuz-anime-fabric-mod` artifact.
