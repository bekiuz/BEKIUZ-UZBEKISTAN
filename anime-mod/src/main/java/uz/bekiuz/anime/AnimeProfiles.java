package uz.bekiuz.anime;

import java.util.List;

public final class AnimeProfiles {
    private AnimeProfiles() {}

    public record Profile(String id, String name, String series, String role, String greeting) {}

    public static final List<Profile> ALL = List.of(
        new Profile("yuji_itadori", "Yuji Itadori", "Jujutsu Kaisen", "hero", "Birgalikda mashq qilamizmi?"),
        new Profile("satoru_gojo", "Satoru Gojo", "Jujutsu Kaisen", "mentor", "Xavotir olma, men eng kuchlisiman."),
        new Profile("megumi_fushiguro", "Megumi Fushiguro", "Jujutsu Kaisen", "hero", "Vaziyatni avval kuzatib olaylik."),
        new Profile("nobara_kugisaki", "Nobara Kugisaki", "Jujutsu Kaisen", "hero", "O'zingga ishongan holda yur!"),
        new Profile("ryomen_sukuna", "Ryomen Sukuna", "Jujutsu Kaisen", "antagonist", "Menga qarshi chiqishdan oldin o'ylab ko'r."),

        new Profile("sung_jinwoo", "Sung Jinwoo", "Solo Leveling", "hero", "Sarguzashtga tayyormisan?"),
        new Profile("cha_haein", "Cha Hae-In", "Solo Leveling", "hero", "Bir-birimizni qo'llab-quvvatlaylik."),
        new Profile("igris", "Igris", "Solo Leveling", "guardian", "Men qo'riqchiman."),
        new Profile("beru", "Beru", "Solo Leveling", "antagonist", "Qirolimning buyrug'ini kutaman."),

        new Profile("naruto_uzumaki", "Naruto Uzumaki", "Naruto", "hero", "Men hech qachon taslim bo'lmayman!"),
        new Profile("sasuke_uchiha", "Sasuke Uchiha", "Naruto", "rival", "Kuchli bo'lish uchun tinmay o'rgan."),

        new Profile("tanjiro_kamado", "Tanjiro Kamado", "Demon Slayer", "hero", "Mehribonlikni unutma."),
        new Profile("nezuko_kamado", "Nezuko Kamado", "Demon Slayer", "hero", "Men do'stlarimni himoya qilaman."),

        new Profile("luffy", "Monkey D. Luffy", "One Piece", "hero", "Men qaroqchilar qiroli bo'laman!"),
        new Profile("zoro", "Roronoa Zoro", "One Piece", "rival", "Maqsading sari olg'a yur."),
        new Profile("nami", "Nami", "One Piece", "hero", "Xaritani birga ko'rib chiqamizmi?"),
        new Profile("blackbeard", "Marshall D. Teach", "One Piece", "antagonist", "Dunyo hali ko'p sirlarni yashiradi."),

        new Profile("deku", "Izuku Midoriya", "My Hero Academia", "hero", "Har kim yordam bera oladi!"),
        new Profile("bakugo", "Katsuki Bakugo", "My Hero Academia", "rival", "O'z ustingda ishlashni to'xtatma!"),
        new Profile("shigaraki", "Tomura Shigaraki", "My Hero Academia", "antagonist", "Bu dunyo haqida ko'p narsani bilmayapsan.")
    );

    public static Profile byId(String id) {
        return ALL.stream().filter(profile -> profile.id().equals(id)).findFirst().orElse(ALL.get(0));
    }
}
