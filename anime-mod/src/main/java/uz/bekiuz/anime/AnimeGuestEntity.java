package uz.bekiuz.anime;

import net.minecraft.entity.EntityType;
import net.minecraft.entity.ai.goal.ActiveTargetGoal;
import net.minecraft.entity.ai.goal.LookAroundGoal;
import net.minecraft.entity.ai.goal.RevengeGoal;
import net.minecraft.entity.ai.goal.LookAtEntityGoal;
import net.minecraft.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.entity.ai.goal.SwimGoal;
import net.minecraft.entity.ai.goal.WanderAroundFarGoal;
import net.minecraft.entity.attribute.DefaultAttributeContainer;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.entity.effect.StatusEffectInstance;
import net.minecraft.entity.effect.StatusEffects;
import net.minecraft.entity.mob.HostileEntity;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.entity.mob.PathAwareEntity;
import net.minecraft.entity.passive.VillagerEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.registry.entry.RegistryEntry;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Hand;
import net.minecraft.world.World;

public class AnimeGuestEntity extends PathAwareEntity {
    private static final String QUEST_ACTIVE = "bekiuz_anime_quest_active";
    private static final String QUEST_MET_NPC = "bekiuz_anime_quest_met_npc";

    private final AnimeProfiles.Profile profile;
    private int socialCooldown;
    private int techniqueCooldown;

    public AnimeGuestEntity(EntityType<? extends PathAwareEntity> type, World world, AnimeProfiles.Profile profile) {
        super(type, world);
        this.profile = profile;
        this.setCustomName(Text.literal(profile.name()));
        this.setCustomNameVisible(true);
        this.setPersistent();
        applyRoleStats();
    }

    public static DefaultAttributeContainer.Builder createAttributes() {
        return MobEntity.createMobAttributes()
            .add(EntityAttributes.MAX_HEALTH, 32.0)
            .add(EntityAttributes.MOVEMENT_SPEED, 0.29)
            .add(EntityAttributes.ATTACK_DAMAGE, 4.0)
            .add(EntityAttributes.ARMOR, 2.0)
            .add(EntityAttributes.KNOCKBACK_RESISTANCE, 0.05)
            .add(EntityAttributes.FOLLOW_RANGE, 28.0);
    }

    private void applyRoleStats() {
        if (!profile.role().equals("antagonist")) return;

        double health = 64.0;
        double damage = 8.0;
        double armor = 5.0;
        double speed = 0.32;
        double resistance = 0.2;

        switch (profile.id()) {
            case "ryomen_sukuna" -> {
                health = 120.0;
                damage = 16.0;
                armor = 8.0;
                speed = 0.36;
                resistance = 0.35;
            }
            case "tomura_shigaraki" -> {
                health = 96.0;
                damage = 13.0;
                armor = 6.0;
                speed = 0.34;
                resistance = 0.3;
            }
            case "blackbeard" -> {
                health = 110.0;
                damage = 14.0;
                armor = 9.0;
                speed = 0.30;
                resistance = 0.4;
            }
            case "beru" -> {
                health = 88.0;
                damage = 12.0;
                armor = 5.0;
                speed = 0.39;
                resistance = 0.25;
            }
            default -> { }
        }

        getAttributeInstance(EntityAttributes.MAX_HEALTH).setBaseValue(health);
        getAttributeInstance(EntityAttributes.ATTACK_DAMAGE).setBaseValue(damage);
        getAttributeInstance(EntityAttributes.ARMOR).setBaseValue(armor);
        getAttributeInstance(EntityAttributes.MOVEMENT_SPEED).setBaseValue(speed);
        getAttributeInstance(EntityAttributes.KNOCKBACK_RESISTANCE).setBaseValue(resistance);
        getAttributeInstance(EntityAttributes.FOLLOW_RANGE).setBaseValue(40.0);
        setHealth((float) health);
    }

    public AnimeProfiles.Profile getProfile() {
        return profile;
    }

    public String relationshipTo(AnimeGuestEntity other) {
        if (other == this) return "self";
        boolean sameSeries = profile.series().equals(other.profile.series());
        boolean thisAntagonist = profile.role().equals("antagonist");
        boolean otherAntagonist = other.profile.role().equals("antagonist");

        if (sameSeries && (thisAntagonist || otherAntagonist)) return "rival";
        if (sameSeries && (profile.role().equals("mentor") || other.profile.role().equals("mentor"))) {
            return "mentor_and_student";
        }
        if (sameSeries) return "ally";
        if (thisAntagonist || otherAntagonist) return "wary";
        return "neutral";
    }

    @Override
    protected void initGoals() {
        goalSelector.add(0, new SwimGoal(this));
        if (!profile.role().equals("antagonist")) {
            goalSelector.add(2, new MeleeAttackGoal(this, 1.12, true));
            targetSelector.add(1, new ActiveTargetGoal<>(this, HostileEntity.class, true));
        } else {
            goalSelector.add(2, new MeleeAttackGoal(this, 1.18, true));
            targetSelector.add(1, new ActiveTargetGoal<AnimeGuestEntity>(this, AnimeGuestEntity.class, true));
            targetSelector.add(2, new ActiveTargetGoal<PlayerEntity>(this, PlayerEntity.class, true));
            targetSelector.add(3, new ActiveTargetGoal<VillagerEntity>(this, VillagerEntity.class, true));
            targetSelector.add(4, new RevengeGoal(this));
        }
        goalSelector.add(5, new LookAtEntityGoal(this, PlayerEntity.class, 10.0f));
        goalSelector.add(6, new LookAtEntityGoal(this, AnimeGuestEntity.class, 8.0f));
        goalSelector.add(7, new WanderAroundFarGoal(this, 0.8));
        goalSelector.add(8, new LookAroundGoal(this));
    }

    public void activateSignatureTechnique() {
        if (!(getWorld() instanceof ServerWorld serverWorld) || techniqueCooldown > 0) return;
        techniqueCooldown = 100;
        double radius = 6.0;
        String id = profile.id();

        if (id.equals("satoru_gojo")) {
            serverWorld.spawnParticles(ParticleTypes.END_ROD, getX(), getY() + 1.0, getZ(),
                48, 1.2, 1.0, 1.2, 0.08);
            affectNearbyMonsters(serverWorld, radius, StatusEffects.SLOWNESS, 80, 3);
            serverWorld.spawnParticles(ParticleTypes.ENCHANT, getX(), getY() + 1.0, getZ(),
                36, 1.0, 0.8, 1.0, 0.5);
        } else if (id.equals("ryomen_sukuna") || id.equals("tomura_shigaraki")
                || id.equals("blackbeard")) {
            serverWorld.spawnParticles(ParticleTypes.SOUL_FIRE_FLAME, getX(), getY() + 1.0, getZ(),
                40, 1.0, 0.8, 1.0, 0.04);
            affectNearbyMonsters(serverWorld, radius, StatusEffects.WEAKNESS, 100, 1);
            affectNearbyMonsters(serverWorld, radius, StatusEffects.SLOWNESS, 60, 1);
        } else if (id.equals("sung_jinwoo") || id.equals("igris") || id.equals("beru")) {
            serverWorld.spawnParticles(ParticleTypes.PORTAL, getX(), getY() + 1.0, getZ(),
                50, 0.9, 1.0, 0.9, 0.15);
            affectNearbyMonsters(serverWorld, radius, StatusEffects.GLOWING, 100, 0);
            affectNearbyMonsters(serverWorld, radius, StatusEffects.SLOWNESS, 50, 1);
        } else {
            serverWorld.spawnParticles(ParticleTypes.CRIT, getX(), getY() + 1.0, getZ(),
                30, 0.8, 0.8, 0.8, 0.15);
            affectNearbyMonsters(serverWorld, radius, StatusEffects.GLOWING, 60, 0);
        }
    }

    private void affectNearbyMonsters(ServerWorld world, double radius,
                                      RegistryEntry<net.minecraft.entity.effect.StatusEffect> effect,
                                      int duration, int amplifier) {
        world.getEntitiesByClass(HostileEntity.class, getBoundingBox().expand(radius),
            entity -> entity.isAlive()).forEach(entity ->
                entity.addStatusEffect(new StatusEffectInstance(effect, duration, amplifier)));
    }

    @Override
    public void tick() {
        super.tick();
        if (techniqueCooldown > 0) techniqueCooldown--;
        if (getWorld().isClient || ++socialCooldown < 100) return;
        socialCooldown = 0;

        AnimeGuestEntity nearby = getWorld().getEntitiesByClass(
            AnimeGuestEntity.class,
            getBoundingBox().expand(6.0),
            entity -> entity != this && entity.isAlive()
        ).stream().findFirst().orElse(null);

        if (nearby != null) {
            getLookControl().lookAt(nearby, 15.0f, 15.0f);
            if (squaredDistanceTo(nearby) < 9.0 && getWorld() instanceof ServerWorld serverWorld) {
                String relation = relationshipTo(nearby);
                if (relation.equals("ally") || relation.equals("mentor_and_student")) {
                    serverWorld.spawnParticles(ParticleTypes.HAPPY_VILLAGER,
                        getX(), getY() + 2.0, getZ(), 3, 0.25, 0.25, 0.25, 0.01);
                } else if (relation.equals("rival") || relation.equals("wary")) {
                    serverWorld.spawnParticles(ParticleTypes.ANGRY_VILLAGER,
                        getX(), getY() + 2.0, getZ(), 2, 0.2, 0.25, 0.2, 0.01);
                }
            }
        }
    }

    @Override
    protected ActionResult interactMob(PlayerEntity player, Hand hand) {
        if (!getWorld().isClient && player instanceof ServerPlayerEntity serverPlayer) {
            serverPlayer.sendMessage(
                Text.literal(profile.name() + ": " + profile.greeting() + " [" + profile.series()
                    + " / " + profile.role() + "]"),
                false
            );

            if (serverPlayer.getCommandTags().contains(QUEST_ACTIVE)) {
                serverPlayer.addCommandTag(QUEST_MET_NPC);
                serverPlayer.sendMessage(Text.literal("Topshiriq: anime qahramoni bilan uchrashding! /anime quest claim"), false);
            }

            if (profile.id().equals("satoru_gojo") || profile.id().equals("ryomen_sukuna")
                    || profile.id().equals("sung_jinwoo") || profile.role().equals("antagonist")) {
                activateSignatureTechnique();
            }
        }
        return ActionResult.SUCCESS;
    }
}
