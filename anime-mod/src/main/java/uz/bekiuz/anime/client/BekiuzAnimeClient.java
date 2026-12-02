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
        BekiuzAnimeMod.CHARACTERS.values().forEach(type ->
            EntityRendererRegistry.register(type, AnimeGuestRenderer::new)
        );
    }

    private static final class AnimeGuestRenderState extends BipedEntityRenderState {
        String role = "hero";
        String characterId = "";
    }

    private static final class AnimeRigModel extends BipedEntityModel<AnimeGuestRenderState> {
        AnimeRigModel(ModelPart root) {
            super(root);
        }

        @Override
        public void setAngles(AnimeGuestRenderState state) {
            super.setAngles(state);
            head.xScale = 1.0f;
            head.yScale = 1.0f;
            body.xScale = 1.0f;
            body.zScale = 1.0f;
            hat.xScale = 1.0f;
            hat.yScale = 1.0f;
            float wave = (float) Math.sin(state.age * 0.12f);
            switch (state.characterId) {
                case "satoru_gojo" -> {
                    head.yScale = 1.08f;
                    hat.yScale = 1.18f;
                    rightArm.pitch = -1.25f + wave * 0.12f;
                    leftArm.pitch = -0.15f;
                    head.yaw += wave * 0.08f;
                }
                case "ryomen_sukuna", "tomura_shigaraki", "blackbeard" -> {
                    body.xScale = 1.08f;
                    body.zScale = 1.08f;
                    head.yScale = 1.04f;
                    rightArm.pitch = -0.35f + wave * 0.08f;
                    leftArm.pitch = -0.35f - wave * 0.08f;
                    head.pitch += 0.08f;
                }
                case "sung_jinwoo", "igris", "beru" -> {
                    body.xScale = 0.94f;
                    head.yScale = 1.05f;
                    rightArm.pitch = -0.18f + wave * 0.07f;
                    leftArm.pitch = -0.18f - wave * 0.07f;
                }
                case "yuji_itadori", "naruto_uzumaki", "tanjiro_kamado", "deku" -> {
                    rightArm.pitch += wave * 0.14f;
                    leftArm.pitch -= wave * 0.14f;
                }
                default -> {
                    if ("antagonist".equals(state.role)) {
                        rightArm.pitch -= wave * 0.06f;
                        leftArm.pitch += wave * 0.06f;
                    }
                }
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
            state.characterId = entity.getProfile().id();
        }

        @Override
        public Identifier getTexture(AnimeGuestRenderState state) {
            return Identifier.of("bekiuz_anime", "textures/entity/" + state.characterId + ".png");
        }
    }
}
