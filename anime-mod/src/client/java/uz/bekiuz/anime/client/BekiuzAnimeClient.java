package uz.bekiuz.anime.client;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.minecraft.client.render.entity.PlayerEntityRenderer;
import net.minecraft.client.render.entity.EntityRendererFactory;
import net.minecraft.client.render.entity.model.EntityModelLayers;
import net.minecraft.client.render.entity.model.PlayerEntityModel;
import net.minecraft.util.Identifier;
import uz.bekiuz.anime.BekiuzAnimeMod;

public class BekiuzAnimeClient implements ClientModInitializer {
    @Override
    public void onInitializeClient() {
        BekiuzAnimeMod.CHARACTERS.values().forEach(type ->
            EntityRendererRegistry.register(type, AnimeGuestRenderer::new)
        );
    }

    private static final class AnimeGuestRenderer extends PlayerEntityRenderer {
        AnimeGuestRenderer(EntityRendererFactory.Context context) {
            super(context, false);
        }

        @Override
        public Identifier getTexture(net.minecraft.entity.LivingEntity entity) {
            return Identifier.ofVanilla("textures/entity/steve.png");
        }
    }
}
