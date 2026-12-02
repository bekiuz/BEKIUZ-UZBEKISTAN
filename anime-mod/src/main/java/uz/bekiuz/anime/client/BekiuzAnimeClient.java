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
            float wave = (float) Math.sin(state.age * 0.12f);
            switch (state.characterId) {
                case "satoru_gojo" -> {
                    rightArm.pitch = -1.25f + wave * 0.12f;
                    leftArm.pitch = -0.15f;
                    head.yaw += wave * 0.08f;
                }
                case "ryomen_sukuna", "tomura_shigaraki", "blackbeard" -> {
                    body.pitch = 0.12f;
                    rightArm.pitch = -0.35f + wave * 0.08f;
                    leftArm.pitch = -0.35f - wave * 0.08f;
                    head.pitch += 0.08f;
                }
                case "sung_jinwoo", "igris", "beru" -> {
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
            return Identifier.ofVanilla("textures/entity/player/wide/steve.png");
        }
    }
}
