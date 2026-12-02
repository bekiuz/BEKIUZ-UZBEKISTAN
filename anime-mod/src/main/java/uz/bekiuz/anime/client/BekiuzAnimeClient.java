package uz.bekiuz.anime.client;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.minecraft.client.render.entity.EntityRendererFactory;
import net.minecraft.client.render.entity.MobEntityRenderer;
import net.minecraft.client.render.entity.model.EntityModelLayers;
import net.minecraft.client.render.entity.model.PlayerEntityModel;
import net.minecraft.client.model.ModelPart;
import net.minecraft.util.Identifier;
import uz.bekiuz.anime.AnimeGuestEntity;
import uz.bekiuz.anime.BekiuzAnimeMod;

public class BekiuzAnimeClient implements ClientModInitializer {
    @Override
    public void onInitializeClient() {
        BekiuzAnimeMod.CHARACTERS.values().forEach(type ->
            EntityRendererRegistry.register(type, AnimeGuestRenderer::new)
        );
    }

    private static final class AnimeRigModel extends PlayerEntityModel<AnimeGuestEntity> {
        AnimeRigModel(ModelPart root) {
            super(root, false);
        }

        @Override
        public void setAngles(AnimeGuestEntity entity, float limbAngle, float limbDistance,
                              float animationProgress, float headYaw, float headPitch) {
            super.setAngles(entity, limbAngle, limbDistance, animationProgress, headYaw, headPitch);
            float idleMotion = (float) Math.sin(animationProgress * 0.08f) * 0.06f;
            if ("antagonist".equals(entity.getProfile().role())) {
                rightArm.pitch -= idleMotion;
                leftArm.pitch += idleMotion;
            } else {
                rightArm.pitch += idleMotion;
            }
        }
    }

    private static final class AnimeGuestRenderer
        extends MobEntityRenderer<AnimeGuestEntity, AnimeRigModel> {
        AnimeGuestRenderer(EntityRendererFactory.Context context) {
            super(context, new AnimeRigModel(context.getPart(EntityModelLayers.PLAYER)), 0.45f);
        }

        @Override
        public Identifier getTexture(AnimeGuestEntity entity) {
            return Identifier.ofVanilla("textures/entity/player/wide/steve.png");
        }
    }
}
