"""Billboard artwork: adverts for invented brands, composed from Poly Haven product renders and panoramas (CC0). -> public/tiles/ads.webp
Atlas 4096 x 4096: 12 wide (1024 x 512), 8 tall (512 x 1024), 16 square (512 x 512), 2 extra wide (2048 x 512) for the block-long display."""
from art import *
wide = [
    lambda: text(text(shade(grade(view("umhlanga_sunrise", *W_, 180, 4, 80)), "left", .35, .6), "Wake up somewhere else", .06, .30, .105, "light", anchor="l"), "ALBATROSS AIR", .06, .90, .055, "sans", track=.25, anchor="l"),
    lambda: text(text(put(studio(*W_, (30, 6, 8), (196, 30, 34), .68, .5), cut("food_pomegranate_01"), .72, .90, .78, light=1.2), "ROSSO", .07, .55, .24, "didot", (255, 240, 225), .06, "l"), "pomegranate, pressed cold", .075, .68, .062, "serifi", (255, 205, 190), anchor="l"),
    lambda: text(text(put(studio(*W_, (16, 17, 20), (108, 112, 120), .3, .45, floor=.8), cut("Camera_01"), .30, .93, .84, light=1.25), "See it. Keep it.", .60, .46, .115, "light", anchor="l"), "HALDEN OPTICS", .60, .62, .05, "sans", (236, 190, 90), .3, "l"),
    lambda: text(text(grade(view("shanghai_bund", *W_, 175, 8, 70), 1.2, 1.3), "THE CITY NEVER ENDS", .5, .22, .10, "narrow", track=.12, glow=.6), "NORTHLINE HOTELS", .5, .92, .048, "sans", (255, 225, 160), .35),
    lambda: text(text(put(studio(*W_, (205, 120, 20), (255, 196, 60), .32, .45), cut("boombox"), .34, .88, .74), "TURN", .64, .47, .19, "bold", ink, anchor="l"), "IT UP", .64, .67, .19, "bold", (255, 255, 255), anchor="l"),
    lambda: text(text(put(studio(*W_, (222, 205, 180), (250, 242, 228), .7, .5, floor=.82), cut("croissant"), .73, .84, .40, light=1.12), "Baked at", .07, .42, .13, "serifi", (92, 52, 24), anchor="l"), "four this morning", .07, .56, .092, "serifi", (92, 52, 24), anchor="l"),
    lambda: text(text(shade(grade(view("table_mountain_1", *W_, 20, 2, 80)), "bottom", .6), "GO FURTHER OUT", .5, .84, .13, "narrow", track=.06), "RIDGEWAY  OUTDOOR", .5, .94, .042, "sans", (235, 235, 230), .3),
    lambda: text(text(rays(*W_, (255, 170, 70)), "MIDNIGHT ON MERCER", .5, .58, .125, "didot", (255, 226, 160), .05, glow=.8), "A NEW MUSICAL   ·   NOW IN PREVIEWS", .5, .74, .045, "sans", (240, 225, 210), .16),
    lambda: text(text(put(studio(*W_, (90, 8, 40), (240, 88, 130), .3, .45), cut("strawberry_chocolate_cake"), .29, .88, .56, light=1.15), "Say yes", .61, .48, .165, "serifi", anchor="l"), "to the second slice", .615, .61, .068, "serifi", (255, 220, 226), anchor="l"),
    lambda: text(text(shade(grade(view("pink_sunrise", *W_, 230, 6, 75), 1.1, 1.3), "bottom", .5), "Electric, all the way.", .5, .82, .11, "light"), "VOLANT MOTORS", .5, .93, .045, "sans", track=.4),
    lambda: text(text(put(put(put(studio(*W_, (8, 60, 52), (70, 190, 150), .5, .5), cut("food_lime_01"), .13, .92, .56), cut("lemon"), .865, .93, .62), cut("food_lime_01"), .73, .96, .30, 25), "ZEST", .47, .52, .27, "bold", (250, 255, 220), .02), "sparkling  ·  nothing added", .47, .64, .05, "sans", (230, 255, 235)),
    lambda: text(text(grade(view("spiaggia_di_mondello", *W_, 185, 3, 80), 1.1, 1.3), "Winter is optional", .5, .26, .125, "light"), "SOLENA RESORTS", .5, .92, .05, "sans", track=.35)]
tall = [
    lambda: text(text(put(studio(*T_, (12, 14, 24), (74, 84, 120), .5, .42, .6), cut("vintage_pocket_watch"), .5, .72, .56, light=1.25), "Time, kept.", .5, .82, .062, "serifi", (240, 225, 195)), "ARDENNE & FILS", .5, .90, .026, "sans", (214, 180, 110), .3),
    lambda: text(text(put(studio(*T_, (120, 10, 24), (240, 50, 60), .5, .5, .6), cut("Camera_01"), .5, .72, .30, light=1.3), "NOIR", .5, .20, .115, "didot", (255, 240, 226), .2), "HALDEN  ·  BLACK AND WHITE", .5, .90, .026, "sans", (255, 214, 206), .2),
    lambda: text(text(shade(grade(view("venice_sunset", *T_, 180, 6, 58), 1.12, 1.3), "bottom", .65), "Stay", .10, .83, .10, "didot", anchor="l"), "a little longer", .10, .89, .05, "serifi", anchor="l"),
    lambda: text(text(text(put(rays(*T_, (90, 130, 255), 7), cut("Ukulele_01"), .5, .80, .52, 12, .4, .1, 1.25), "SMALL", .5, .12, .095, "bold", (255, 236, 150)), "HOURS", .5, .20, .095, "bold", (255, 236, 150)), "THE BROADWAY MUSICAL", .5, .92, .024, "sans", track=.22),
    lambda: text(text(put(studio(*T_, (240, 176, 20), (255, 224, 90), .5, .5, .7), cut("lemon"), .5, .80, .50, 14), "LIMÓN", .5, .19, .115, "bold", (30, 84, 40)), "all squeeze", .5, .90, .055, "serifi", (30, 84, 40)),
    lambda: text(text(shade(grade(view("autumn_forest_04", *T_, 60, 4, 62), 1.15, 1.25), "top", .55), "LAYERS", .5, .13, .085, "narrow", track=.18), "THE FALL COLLECTION", .5, .175, .024, "sans", track=.24),
    lambda: text(text(put(studio(*T_, (214, 190, 170), (250, 236, 222), .5, .5, .7, floor=.78), cut("carrot_cake"), .5, .82, .34, light=1.1), "Butter &", .5, .20, .085, "serifi", (110, 54, 30)), "Bloom", .5, .29, .105, "serifi", (110, 54, 30)),
    lambda: text(text(text(put(studio(*T_, (4, 40, 120), (30, 150, 240), .5, .5, .6), cut("boombox"), .5, .74, .30, light=1.15), "LOUD", .5, .20, .14, "bold", (255, 240, 90)), "LOUDER", .5, .31, .095, "bold"), "radio is back", .5, .88, .05, "serifi", (225, 240, 255))]
square = [
    lambda: text(put(studio(*Q_, (18, 40, 38), (120, 170, 158), .5, .5, floor=.78), cut("tea_set_01"), .5, .84, .38, light=1.05), "Slow down.", .5, .26, .12, "serifi"),
    lambda: text(text(studio(*Q_, (10, 40, 160), (40, 110, 255), .3, .2, .9), "72°", .5, .60, .36, "light"), "CLEAR  ·  TIMES SQ", .5, .76, .055, "sans", track=.12),
    lambda: text(put(studio(*Q_, (190, 20, 24), (255, 82, 60), .5, .5), cut("strawberry_chocolate_cake"), .5, .86, .52, light=1.15), "SWEET", .5, .26, .19, "bold"),
    lambda: text(text(rays(*Q_, (230, 60, 180), 7), "ENCORE!", .5, .52, .15, "didot", (255, 215, 240), .08, glow=.8), "FINAL WEEKS", .5, .66, .06, "sans", track=.3),
    lambda: text(text(grade(view("umhlanga_sunrise", *Q_, 150, 10, 60), 1.15, 1.35), "breathe", .5, .40, .15, "light"), "SPA OCEANE", .5, .90, .045, "sans", track=.4),
    lambda: text(text(studio(*Q_, (232, 232, 230), (255, 255, 255)), "NÖRD", .5, .56, .24, "bold", (200, 20, 28)), "furniture for small apartments", .5, .69, .054, "sans", ink),
    lambda: text(put(studio(*Q_, (30, 30, 34), (150, 150, 156), .5, .5), cut("Camera_01"), .5, .92, .64, light=1.2), "HALDEN", .5, .20, .10, "sans", (255, 255, 255), .3),
    lambda: text(text(studio(*Q_, (4, 60, 50), (10, 150, 110), .7, .3, .9), "Send it", .5, .48, .17, "sans"), "home in seconds", .5, .64, .095, "light"),
    lambda: text(put(studio(*Q_, (235, 160, 20), (255, 214, 80), .5, .5), cut("lemon"), .5, .90, .56, 20), "SOUR", .5, .28, .20, "bold", (40, 60, 20)),
    lambda: text(text(shade(grade(view("venice_sunset", *Q_, 185, 6, 60), 1.12, 1.35), "bottom", .5), "evenings", .5, .82, .13, "serifi"), "ON THE WATER", .5, .92, .045, "sans", track=.3),
    lambda: text(put(studio(*Q_, (14, 16, 30), (90, 96, 140), .5, .5), cut("vintage_pocket_watch"), .5, .80, .62, light=1.25), "ARDENNE", .5, .93, .075, "didot", (236, 214, 160), .2),
    lambda: text(put(studio(*Q_, (224, 200, 170), (252, 240, 222), .5, .5, floor=.74), cut("croissant"), .5, .78, .36, light=1.12), "still warm", .5, .27, .14, "serifi", (92, 52, 24)),
    lambda: text(text(studio(*Q_, (70, 10, 120), (190, 60, 255), .6, .4, .9), "LOUDER", .5, .50, .17, "bold"), "live radio, all night", .5, .64, .07, "light"),
    lambda: text(put(studio(*Q_, (6, 70, 90), (40, 180, 200), .5, .5), cut("boombox"), .5, .86, .56), "PLAY", .5, .24, .17, "bold", (255, 240, 120)),
    lambda: text(text(shade(grade(view("shanghai_bund", *Q_, 170, 10, 60), 1.2, 1.3), "bottom", .55), "after dark", .5, .84, .12, "light"), "NORTHLINE", .5, .93, .05, "sans", (255, 225, 160), .35),
    lambda: text(put(studio(*Q_, (60, 4, 14), (190, 30, 50), .5, .5), cut("food_pomegranate_01"), .5, .90, .60, light=1.2), "ROSSO", .5, .22, .15, "didot", (255, 240, 225), .08)]
B_ = (2048, 512)
band = [
    lambda: text(text(shade(grade(view("shanghai_bund", *B_, 175, 9, 105), 1.25, 1.45), "left", .45, .5), "TONIGHT IS YOURS", .05, .50, .24, "narrow", (255, 255, 255), .05, "l", .7), "NORTHLINE HOTELS   ·   TIMES SQUARE", .052, .68, .075, "sans", (255, 220, 130), .18, "l"),
    lambda: text(text(put(put(put(put(put(studio(*B_, (200, 20, 60), (255, 120, 40), .5, .5, .8), cut("lemon"), .07, .92, .62, 12), cut("food_pomegranate_01"), .20, .95, .74), cut("food_lime_01"), .79, .93, .60), cut("lemon"), .90, .96, .70, -18), cut("food_pomegranate_01"), .985, .90, .5), "SQUEEZE THE DAY", .5, .56, .27, "bold", (255, 250, 225), .01), "ZEST   ·   nothing added, ever", .5, .75, .09, "sans", (255, 240, 200), .06)]
O = Image.new("RGB", (4096, 4096))
for i, f in enumerate(band): O.paste(f(), (i * 2048, 3584))
for i, f in enumerate(wide): O.paste(f(), (i % 4 * 1024, i // 4 * 512))
for i, f in enumerate(tall): O.paste(f(), (i * 512, 1536))
for i, f in enumerate(square): O.paste(f(), (i % 8 * 512, 2560 + i // 8 * 512))
O.save(OUT / "ads.webp", quality=86, method=5); print("ads.webp kB", (OUT / "ads.webp").stat().st_size // 1024)
O.crop((0, 0, 4096, 1536)).resize((1600, 600)).save("shots/ads_a.png"); O.crop((0, 2560, 4096, 4096)).resize((1600, 600)).save("shots/ads_b.png")
