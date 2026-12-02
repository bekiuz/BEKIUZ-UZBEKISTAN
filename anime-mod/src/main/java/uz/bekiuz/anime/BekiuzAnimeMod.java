package uz.bekiuz.anime;

import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricDefaultAttributeRegistry;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricEntityTypeBuilder;
import net.minecraft.entity.EntityDimensions;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.SpawnGroup;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.util.Identifier;

import java.util.LinkedHashMap;
import java.util.Map;

public class BekiuzAnimeMod implements ModInitializer {
    public static final String MOD_ID = "bekiuz_anime";
    public static final Map<String, EntityType<AnimeGuestEntity>> CHARACTERS = new LinkedHashMap<>();

    @Override
    public void onInitialize() {
        for (AnimeProfiles.Profile profile : AnimeProfiles.ALL) {
            Identifier id = Identifier.of(MOD_ID, profile.id());
            EntityType<AnimeGuestEntity> type = Registry.register(
                Registries.ENTITY_TYPE,
                id,
                FabricEntityTypeBuilder.create(
                    SpawnGroup.CREATURE,
                    (entityType, world) -> new AnimeGuestEntity(entityType, world, profile)
                ).dimensions(EntityDimensions.fixed(0.6f, 1.95f))
                 .trackRangeBlocks(12)
                 .trackedUpdateRate(3)
                 .build()
            );
            CHARACTERS.put(profile.id(), type);
            FabricDefaultAttributeRegistry.register(type, AnimeGuestEntity.createAttributes());
        }
    }
}
