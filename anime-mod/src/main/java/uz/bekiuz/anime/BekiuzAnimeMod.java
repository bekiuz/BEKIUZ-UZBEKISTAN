package uz.bekiuz.anime;

import com.mojang.brigadier.arguments.StringArgumentType;
import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricDefaultAttributeRegistry;
import net.fabricmc.fabric.api.object.builder.v1.entity.FabricEntityTypeBuilder;
import net.minecraft.entity.EntityDimensions;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.SpawnGroup;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.text.Text;
import net.minecraft.util.Identifier;

import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.Map;

import static net.minecraft.server.command.CommandManager.argument;
import static net.minecraft.server.command.CommandManager.literal;

public class BekiuzAnimeMod implements ModInitializer {
    public static final String MOD_ID = "bekiuz_anime";
    public static final Map<String, EntityType<AnimeGuestEntity>> CHARACTERS = new LinkedHashMap<>();
    private static final String QUEST_ACTIVE = "bekiuz_anime_quest_active";
    private static final String QUEST_MET_NPC = "bekiuz_anime_quest_met_npc";

    @Override
    public void onInitialize() {
        for (AnimeProfiles.Profile profile : AnimeProfiles.ALL) {
            Identifier id = Identifier.of(MOD_ID, profile.id());
            RegistryKey<EntityType<?>> key = RegistryKey.of(RegistryKeys.ENTITY_TYPE, id);
            EntityType<AnimeGuestEntity> type = Registry.register(
                Registries.ENTITY_TYPE,
                id,
                FabricEntityTypeBuilder.<AnimeGuestEntity>create(
                    SpawnGroup.CREATURE,
                    (entityType, world) -> new AnimeGuestEntity(entityType, world, profile)
                ).dimensions(EntityDimensions.fixed(0.6f, 1.95f))
                 .trackRangeBlocks(12)
                 .trackedUpdateRate(3)
                 .build(key)
            );
            CHARACTERS.put(profile.id(), type);
            FabricDefaultAttributeRegistry.register(type, AnimeGuestEntity.createAttributes());
        }
        registerCommands();
    }

    private void registerCommands() {
        CommandRegistrationCallback.EVENT.register((dispatcher, registryAccess, environment) ->
            dispatcher.register(literal("anime")
                .then(literal("ability").executes(context -> {
                    ServerPlayerEntity player = context.getSource().getPlayerOrThrow();
                    AnimeGuestEntity nearest = player.getWorld().getEntitiesByClass(
                        AnimeGuestEntity.class, player.getBoundingBox().expand(32.0),
                        entity -> entity.isAlive()
                    ).stream().min(Comparator.comparingDouble(player::squaredDistanceTo)).orElse(null);

                    if (nearest == null) {
                        context.getSource().sendFeedback(() -> Text.literal("Yaqinda anime qahramoni yo'q."), false);
                        return 0;
                    }
                    nearest.activateSignatureTechnique();
                    context.getSource().sendFeedback(
                        () -> Text.literal(nearest.getProfile().name() + " maxsus texnikasini ishlatdi!"), false);
                    return 1;
                }))
                .then(literal("quest")
                    .then(literal("start").executes(context -> {
                        ServerPlayerEntity player = context.getSource().getPlayerOrThrow();
                        player.addCommandTag(QUEST_ACTIVE);
                        player.removeCommandTag(QUEST_MET_NPC);
                        context.getSource().sendFeedback(
                            () -> Text.literal("Topshiriq boshlandi: istalgan anime qahramoni bilan uchrash."), false);
                        return 1;
                    }))
                    .then(literal("status").executes(context -> {
                        ServerPlayerEntity player = context.getSource().getPlayerOrThrow();
                        boolean active = player.getCommandTags().contains(QUEST_ACTIVE);
                        boolean met = player.getCommandTags().contains(QUEST_MET_NPC);
                        String status = !active ? "Faol topshiriq yo'q. /anime quest start"
                            : met ? "Qahramon bilan uchrashding. Mukofot: /anime quest claim"
                            : "Topshiriq faol: anime qahramonini top.";
                        context.getSource().sendFeedback(() -> Text.literal(status), false);
                        return 1;
                    }))
                    .then(literal("claim").executes(context -> {
                        ServerPlayerEntity player = context.getSource().getPlayerOrThrow();
                        if (!player.getCommandTags().contains(QUEST_ACTIVE)
                                || !player.getCommandTags().contains(QUEST_MET_NPC)) {
                            context.getSource().sendFeedback(
                                () -> Text.literal("Avval /anime quest start qil va anime qahramoni bilan uchrash."), false);
                            return 0;
                        }
                        player.removeCommandTag(QUEST_ACTIVE);
                        player.removeCommandTag(QUEST_MET_NPC);
                        player.addExperience(10);
                        context.getSource().sendFeedback(
                            () -> Text.literal("Topshiriq bajarildi! +10 XP"), false);
                        return 1;
                    }))
                )
                .then(literal("talk").then(argument("character", StringArgumentType.word()).executes(context -> {
                    String id = StringArgumentType.getString(context, "character");
                    AnimeProfiles.Profile profile = AnimeProfiles.byId(id);
                    context.getSource().sendFeedback(
                        () -> Text.literal(profile.name() + ": " + profile.greeting()), false);
                    return 1;
                })))
            )
        );
    }
}
