"""Cut the round profile pictures of the reviewers: characters/avatars/<id>.jpg.

Each entry is (image, centre x, centre y, side): the centre is a fraction of the
width/height, the side a fraction of the width. A review uses a picture with
"avatar": "<id>" in novels/catalog.json. Characters who appear in no
illustration have an emoji there instead.

    python3 tools/avatares.py .
"""
import os, sys
from PIL import Image, ImageOps

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
SIZE = 160
DARK = {"dima-voice"}  # night scenes that need more light at this size

CROP = {
    "natasha": ("characters/img/natasha-1.jpg", 0.502, 0.098, 0.252),
    "luis": ("characters/img/luis-1.jpg", 0.431, 0.22, 0.18),
    "zmaj": ("characters/img/zmaj-1.jpg", 0.32, 0.42, 0.62),
    "julieta": ("novels/anomalia/img/05-1.jpg", 0.397, 0.332, 0.282),
    "milena": ("novels/divlji-chas-bestijarijum/cover.jpg", 0.483, 0.342, 0.404),
    "milica": ("novels/divlji-chas-bestijarijum/img/01.jpg", 0.338, 0.209, 0.203),
    "natalia-anomalnyj": ("characters/img/natalia-anomalnyj-2.jpg", 0.38, 0.302, 0.319),
    "zorro-madera": ("novels/anomalia/img/09-1.jpg", 0.655, 0.505, 0.27),
    "natalia-fader": ("characters/img/natalia-fader-4.jpg", 0.642, 0.242, 0.302),
    "luis-fader": ("characters/img/luis-fader-1.jpg", 0.465, 0.261, 0.63),
    "sergio-fader": ("characters/img/sergio-fader-1.jpg", 0.264, 0.271, 0.418),
    "oxana-voice": ("characters/img/oxana-voice-1.jpg", 0.487, 0.265, 0.586),
    "sasha-voice": ("characters/img/sasha-voice-1.jpg", 0.681, 0.367, 0.299),
    "dima-voice": ("characters/img/dima-voice-1.jpg", 0.363, 0.34, 0.32),
    "franco": ("characters/img/franco-1.jpg", 0.373, 0.094, 0.191),
    "chiara": ("characters/img/chiara-1.jpg", 0.764, 0.1, 0.194),
    "lucrecia": ("characters/img/lucrezia-schmidt-1.jpg", 0.603, 0.333, 0.425),
    "agente-l": ("characters/img/agente-l-1.jpg", 0.515, 0.113, 0.294),
    "sofia-north": ("characters/img/sofia-north-1.jpg", 0.423, 0.257, 0.312),
    "lucy-thorne": ("characters/img/lucy-thorne-1.jpg", 0.569, 0.199, 0.348),
    "luis-praha": ("characters/img/luis-praha-1.jpg", 0.564, 0.271, 0.333),
    "vasily": ("characters/img/vasily-2.jpg", 0.453, 0.337, 0.436),
    "nadya": ("characters/img/nadya-date-2.jpg", 0.426, 0.263, 0.491),
    "marcos": ("characters/img/marcos-1.jpg", 0.597, 0.269, 0.354),
    "alicia": ("characters/img/alicia-4.jpg", 0.528, 0.258, 0.503),
    "condena": ("novels/el-tren-fantasma/img/13-1.jpg", 0.52, 0.21, 0.3),
    "sofia-impostor": ("novels/el-impostor/img/03-1.jpg", 0.27, 0.246, 0.208),
    "daniel-impostor": ("novels/el-impostor/cover.jpg", 0.885, 0.312, 0.317),
    "voroncov": ("novels/koordinaty-lyubvi/img/05-1.jpg", 0.653, 0.23, 0.157),
    "timka": ("novels/koordinaty-lyubvi/img/06-1.jpg", 0.382, 0.33, 0.161),
    "marcella": ("novels/l-incubo-di-marcella/cover.jpg", 0.363, 0.407, 0.426),
    "signora-rosa": ("novels/l-incubo-di-marcella/img/08.jpg", 0.674, 0.268, 0.288),
    "jana": ("novels/podzemni-tajemstvi/cover.jpg", 0.53, 0.195, 0.25),
    "lucie": ("novels/podzemni-tajemstvi/cover.jpg", 0.265, 0.145, 0.24),
    "mark-praha": ("novels/podzemni-tajemstvi/cover.jpg", 0.79, 0.225, 0.25),
    "jana-reina": ("novels/la-reina-de-la-vendimia/cover.jpg", 0.36, 0.4, 0.3),
    "yanina": ("novels/kralovna-vinobrani/cover.jpg", 0.72, 0.265, 0.32),
    "robert": ("characters/img/robert-3.jpg", 0.437, 0.293, 1),
    "natalia-cellist": ("novels/predchuvstvie/cover-v2.jpg", 0.766, 0.283, 0.249),
    "kennet": ("characters/img/kennet-1.jpg", 0.447, 0.301, 0.368),
    "oxana-utopia": ("novels/siyayushchij-gorizont/img/07.jpg", 0.514, 0.25, 0.383),
    "sasha-utopia": ("characters/img/sasha-2.jpg", 0.527, 0.445, 1),
    "rosa-kanyon": ("characters/img/rosa-1.jpg", 0.555, 0.377, 0.802),
    "dima-utopia": ("novels/predchuvstvie/img/23-drony.jpg", 0.873, 0.476, 0.157),
    "tatiana": ("characters/img/tatiana-1.jpg", 0.43, 0.398, 0.962),
    "martin": ("characters/img/martin-1.jpg", 0.367, 0.14, 0.192),
    "marina": ("characters/img/marina-2.jpg", 0.692, 0.411, 0.173),
    "natalia-cardio": ("characters/img/natalia-cardiologa-1.jpg", 0.385, 0.375, 0.27),
    "natalia-moscu": ("novels/la-gran-conspiracion/cover.jpg", 0.458, 0.293, 0.223),
    "irina-sogni": ("novels/la-macchina-dei-sogni/cover.jpg", 0.505, 0.553, 0.474),
    "pietro": ("novels/la-macchina-dei-sogni/img/03-a.jpg", 0.661, 0.153, 0.182),
    "carlotta": ("characters/img/carlotta-1.jpg", 0.302, 0.264, 0.21),
    "lorenzo": ("characters/img/lorenzo-1.jpg", 0.534, 0.159, 0.203),
    "alessio": ("characters/img/alessio-3.jpg", 0.741, 0.255, 0.469),
    "laura-bellini": ("characters/img/laura-bellini-1.jpg", 0.41, 0.204, 0.315),
    "fabio": ("novels/la-squadra-invincibile/img/01-01.webp", 0.732, 0.149, 0.201),
    "maria-aquile": ("novels/la-squadra-invincibile/img/10-02.webp", 0.259, 0.193, 0.242),
    "alejandro": ("novels/las-coordenadas-del-amor/images/09.jpg", 0.614, 0.36, 0.439),
    "elena-meteor": ("characters/img/elena-meteor-2.jpg", 0.389, 0.401, 0.304),
    "carla-sabatini": ("novels/lo-scrittore/cover.jpg", 0.501, 0.338, 0.165),
    "natalia-venice": ("characters/img/natalia-venice-1.jpg", 0.424, 0.242, 0.35),
    "roberto-venezia": ("characters/img/roberto-venezia-1.jpg", 0.439, 0.322, 0.493),
    "lis": ("characters/img/lis-1.jpg", 0.42, 0.36, 0.4),
    "natalia-verdegrad": ("characters/img/natalia-verdegrad-1.jpg", 0.6, 0.197, 0.254),
    "marisa": ("novels/volny-lyubvi-gorod-bez-ulybok/img/12-a.jpg", 0.739, 0.219, 0.169),
    "natalia-rezonans": ("characters/img/natalia-rezonans-1.jpg", 0.383, 0.587, 0.501),
    "drakonchik": ("novels/serdce-drakona/img/09-illustration.jpg", 0.87, 0.42, 0.22),
    "nata": ("novels/serdce-drakona/img/16-illustration.jpg", 0.475, 0.285, 0.232),
    "roman-north": ("characters/img/roman-north-3.jpg", 0.361, 0.371, 0.34),
    "lusiana": ("novels/sny-i-zver/cover.jpg", 0.352, 0.482, 0.245),
    "celestio": ("novels/sny-i-zver/cover.jpg", 0.709, 0.491, 0.279),
    "migel": ("novels/strateg/cover-v2.jpg", 0.425, 0.587, 0.558),
    "mike-hill": ("novels/the-lights-of-sinea/img/05.jpg", 0.705, 0.371, 0.197),
    "susan": ("novels/the-lights-of-sinea/img/05.jpg", 0.346, 0.38, 0.209),
    "orsini": ("novels/ti-amo-in-silenzio/img/10-1.jpg", 0.352, 0.17, 0.246),
    "lucia": ("novels/ti-amo-in-silenzio/img/03-1.jpg", 0.26, 0.386, 0.207),
    "roza-lepestki": ("novels/zhenshchina-iz-lepestkov/cover.jpg", 0.504, 0.346, 0.363),
    "laura": ("characters/img/laura-2.jpg", 0.793, 0.48, 0.426),
    "alex-future": ("novels/a-man-from-the-future/img/04.jpg", 0.627, 0.293, 0.201),
    "olga-future": ("characters/img/olga-future-1.jpg", 0.39, 0.194, 0.201),
    "mateus": ("novels/do-outro-lado-do-mundo/img/01-1.jpg", 0.359, 0.3, 0.411),
    "rita": ("novels/do-outro-lado-do-mundo/img/10-1.jpg", 0.646, 0.403, 0.473),
    "castro": ("novels/do-outro-lado-do-mundo/img/05-1.jpg", 0.867, 0.117, 0.225),
    "antonio": ("novels/antonio-e-il-segreto-di-roma/cover.jpg", 0.303, 0.475, 0.376),
    "katerina": ("novels/le-presentimento/cover.jpg", 0.532, 0.433, 0.232),
    "camille": ("novels/reve-turquoise/cover.jpg", 0.428, 0.161, 0.258),
    "frank": ("novels/the-date/cover.jpg", 0.509, 0.412, 0.344),
    "vasily-fore": ("novels/the-foreboding/cover.jpg", 0.363, 0.353, 0.284),
    "charles": ("novels/the-immigrant/cover-v2.jpg", 0.369, 0.391, 0.407),
    "anna-imm": ("novels/the-immigrant/cover-v2.jpg", 0.636, 0.517, 0.343),
}


def main():
    out = os.path.join(ROOT, "characters/avatars")
    os.makedirs(out, exist_ok=True)
    for cid, (src, x, y, side) in CROP.items():
        im = Image.open(os.path.join(ROOT, src)).convert("RGB")
        w, h = im.size
        d = min(int(side * w), w, h)
        left = min(max(0, int(x * w - d / 2)), w - d)
        top = min(max(0, int(y * h - d / 2)), h - d)
        im = im.crop((left, top, left + d, top + d)).resize((SIZE, SIZE), Image.LANCZOS)
        if cid in DARK:
            im = ImageOps.autocontrast(im, cutoff=1).point(lambda v: int(255 * (v / 255) ** .75))
        im.save(os.path.join(out, cid + ".jpg"), quality=84)
    print(len(CROP), "avatars")


if __name__ == "__main__":
    main()
