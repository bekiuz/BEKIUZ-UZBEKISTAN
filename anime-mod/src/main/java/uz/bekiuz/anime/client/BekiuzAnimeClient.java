package uz.bekiuz.anime.client;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.minecraft.client.model.ModelPart;
import net.minecraft.client.render.entity.EntityRendererFactory;
import net.minecraft.client.render.entity.MobEntityRenderer;
import net.minecraft.client.render.entity.model.BipedEntityModel;
import net.minecraft.client.render.entity.model.EntityModelLayers;
import net.minecraft.client.render.entity.state.BipedEntityRenderState;
import net.minecraft.util.Identifier;
import uz.bekiuz.anime.AnimeGuestEntity;
import uz.bekiuz.anime.BekiuzAnimeMod;

public class BekiuzAnimeClient implements ClientModInitializer {
    @Override
    public void onInitializeClient() {
        BekiuzAnimeMod.CHARACTERS.values().forEach(type -> {
            EntityRendererFactory<AnimeGuestEntity> factory = AnimeGuestRenderer::new;
            EntityRendererRegistry.register(type, factory);
        });
    }

    private static final class AnimeGuestRenderState extends BipedEntityRenderState {
        String role = "hero";
    }

    private static final class AnimeRigModel extends BipedEntityModel<AnimeGuestRenderState> {
        AnimeRigModel(ModelPart root) {
            super(root);
        }

        @Override
        public void setAngles(AnimeGuestRenderState state) {
            super.setAngles(state);
            float idleMotion = (float) Math.sin(state.age * 0.08f) * 0.06f;
            if ("antagonist".equals(state.role)) {
                rightArm.pitch -= idleMotion;
                leftArm.pitch += idleMotion;
            } else {
                rightArm.pitch += idleMotion;
            }
        }
    }

    private static final class AnimeGuestRenderer
        extends MobEntityRenderer<AnimeGuestEntity, AnimeGuestRenderState, AnimeRigModel> {
        AnimeGuestRenderer(EntityRendererFactory.Context context) {
            super(context, new AnimeRigModel(context.getPart(EntityModelLayers.PLAYER)), 0.45f);
        }

        @Override
        public AnimeGuestRenderState createRenderState() {
            return new AnimeGuestRenderState();
        }

        @Override
        public void updateRenderState(AnimeGuestEntity entity, AnimeGuestRenderState state, float tickDelta) {
            super.updateRenderState(entity, state, tickDelta);
            state.role = entity.getProfile().role();
        }

        @Override
        public Identifier getTexture(AnimeGuestRenderState state) {
            return Identifier.ofVanilla("textures/entity/player/wide/steve.png");
        }
    }
}
