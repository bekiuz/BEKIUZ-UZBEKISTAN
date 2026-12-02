package uz.bekiuz.anime;

import net.minecraft.entity.EntityType;
import net.minecraft.entity.ai.goal.LookAroundGoal;
import net.minecraft.entity.ai.goal.LookAtEntityGoal;
import net.minecraft.entity.ai.goal.SwimGoal;
import net.minecraft.entity.ai.goal.WanderAroundFarGoal;
import net.minecraft.entity.attribute.DefaultAttributeContainer;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.entity.mob.PathAwareEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Hand;
import net.minecraft.world.World;

public class AnimeGuestEntity extends PathAwareEntity {
    private final AnimeProfiles.Profile profile;
    private int socialCooldown;

    public AnimeGuestEntity(EntityType<? extends PathAwareEntity> type, World world, AnimeProfiles.Profile profile) {
        super(type, world);
        this.profile = profile;
        this.setCustomName(Text.literal(profile.name()));
        this.setCustomNameVisible(true);
        this.setPersistent();
    }

    public static DefaultAttributeContainer.Builder createAttributes() {
        return MobEntity.createMobAttributes()
            .add(EntityAttributes.GENERIC_MAX_HEALTH, 28.0)
            .add(EntityAttributes.GENERIC_MOVEMENT_SPEED, 0.27)
            .add(EntityAttributes.GENERIC_FOLLOW_RANGE, 24.0);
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
        if (sameSeries && profile.role().equals("mentor")) return "mentor_and_student";
        if (sameSeries) return "ally";
        if (thisAntagonist || otherAntagonist) return "wary";
        return "neutral";
    }

    @Override
    protected void initGoals() {
        goalSelector.add(0, new SwimGoal(this));
        goalSelector.add(5, new LookAtEntityGoal(this, PlayerEntity.class, 8.0f));
        goalSelector.add(6, new LookAtEntityGoal(this, AnimeGuestEntity.class, 7.0f));
        goalSelector.add(7, new WanderAroundFarGoal(this, 0.8));
        goalSelector.add(8, new LookAroundGoal(this));
    }

    @Override
    public void tick() {
        super.tick();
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
        if (!getWorld().isClient) {
            player.sendMessage(
                Text.literal(profile.name() + ": " + profile.greeting() + " [" + profile.series()
                    + " / " + profile.role() + "]"),
                false
            );
        }
        return ActionResult.SUCCESS;
    }
}
