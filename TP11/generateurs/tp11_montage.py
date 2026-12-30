"""Assemble plusieurs captures cote a cote, avec une legende sous chacune (TP 11)."""
from PIL import Image, ImageDraw, ImageFont

S = 'C:/mlops/shots/tp11/'
F = ImageFont.truetype('C:/Windows/Fonts/timesbd.ttf', 22)


def montage(sortie, items, hauteur=None, rognage=None):
    imgs = []
    for f, _ in items:
        im = Image.open(S + f).convert('RGB')
        if rognage:
            im = im.crop((0, 0, im.width, min(im.height, rognage)))
        imgs.append(im)
    h = hauteur or max(i.height for i in imgs)
    imgs = [i.resize((int(i.width * h / i.height), h)) for i in imgs]
    marge = 16
    W = sum(i.width for i in imgs) + marge * (len(imgs) + 1)
    H = h + 60
    fond = Image.new('RGB', (W, H), 'white')
    d = ImageDraw.Draw(fond)
    x = marge
    for im, (_, leg) in zip(imgs, items):
        fond.paste(im, (x, 8))
        d.rectangle([x - 1, 7, x + im.width, 8 + im.height], outline=(180, 180, 180))
        tw = d.textlength(leg, font=F)
        d.text((x + (im.width - tw) / 2, h + 20), leg, fill='black', font=F)
        x += im.width + marge
    fond.save(S + sortie)
    print(sortie, fond.size)


montage('m_flask.png', [('tp11_flask_v1_benali.png', '1. Mme Benali (v1)'),
                        ('tp11_flask_v1_moins5.png', '2. montant -5 (v1)'),
                        ('tp11_flask_v1_abc.png', '3. montant abc (v1)'),
                        ('tp11_flask_v2_moins5.png', '4. montant -5 (v2)')], 560, 560)
montage('m_django.png', [('tp11_django_benali.png', '1. Mme Benali'),
                         ('tp11_django_moins5_nav.png', '2. -5, navigateur'),
                         ('tp11_django_t7_moins5.png', '3. -5, serveur Django'),
                         ('tp11_django_t4_conteneur_arrete.png', '4. API arretee')], 560, 560)
montage('m_django2.png', [('tp11_django_d250.png', '250, 84, 1, jour'),
                          ('tp11_django_d12000.png', '12000, 2, 15, nuit')], 560, 560)
montage('m_mobile.png', [('tp11_mob_1_formulaire.png', '1. formulaire'),
                         ('tp11_mob_2_chargement.png', '2. chargement'),
                         ('tp11_mob_3_resultat.png', '3. resultat'),
                         ('tp11_mob_4_erreur.png', '4. erreur (-5)')], 700, 700)
montage('m_tests_a.png', [('tp11_mob_conteneur.png', 'T1. conteneur'),
                          ('tp11_mob_t2_moins5.png', 'T2. montant -5'),
                          ('tp11_mob_t3_cle.png', 'T3. mauvaise cle'),
                          ('tp11_mob_t4_arrete.png', 'T4. conteneur arrete')], 700, 700)
montage('m_tests_b.png', [('tp11_mob_t5_muet_attente.png', 'T5. muette, 3 s'),
                          ('tp11_mob_t5_muet.png', 'T5. muette, 8,5 s'),
                          ('tp11_mob_t6_sanscors.png', 'T6. sans CORS'),
                          ('tp11_mob_t8_horsligne.png', 'T8. hors ligne')], 700, 700)

montage('m_django_dj6.png', [('tp11_django_benali_dj6.png', '1. Mme Benali'),
                             ('tp11_django_moins5_nav_dj6.png', '2. -5, navigateur'),
                             ('tp11_django_t7_dj6.png', '3. -5, serveur Django'),
                             ('tp11_django_t4_dj6.png', '4. API arretee')], 560, 560)
montage('m_django2_dj6.png', [('tp11_django_d250_dj6.png', '250, 84, 1, jour'),
                              ('tp11_django_d12000_dj6.png', '12000, 2, 15, nuit')], 560, 560)
