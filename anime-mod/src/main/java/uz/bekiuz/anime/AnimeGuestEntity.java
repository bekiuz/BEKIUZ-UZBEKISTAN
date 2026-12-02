package uz.bekiuz.anime;

import net.minecraft.entity.EntityType;
import net.minecraft.entity.ai.goal.LookAroundGoal;
import net.minecraft.entity.ai.goal.LookAtEntityGoal;
import net.minecraft.entity.ai.goal.SwimGoal;
import net.minecraft.entity.ai.goal.WanderAroundFarGoal;
import net.minecraft.entity.attribute.DefaultAttributeContainer;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.entity.mob.PathAwareEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.ItemStack;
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
        return PathAwareEntity.createMobAttributes()
            .add(EntityAttributes.GENERIC_MAX_HEALTH, 28.0)
            .add(EntityAttributes.GENERIC_MOVEMENT_SPEED, 0.27)
            .add(EntityAttributes.GENERIC_FOLLOW_RANGE, 24.0);
    }

    public AnimeProfiles.Profile getProfile() {
        return profile;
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
        }
    }

    @Override
    protected ActionResult interactMob(PlayerEntity player, Hand hand) {
        if (!getWorld().isClient) {
            String relationship = profile.series().equals("Jujutsu Kaisen")
                ? "JJK jamoasidan"
                : "boshqa anime olamidan";
            player.sendMessage(
                Text.literal(profile.name() + ": " + profile.greeting() + " [" + relationship + "]"),
                false
            );
            player.getItemCooldownManager().set(player.getStackInHand(hand).getItem(), 10);
        }
        return ActionResult.SUCCESS;
    }

    @Override
    public boolean canPickUpItem(ItemStack stack) {
        return false;
    }
}
