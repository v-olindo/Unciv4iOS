# References

Looked at to learn what each person looked like and wore. Nothing was copied into the repository. All are articles of en.wikipedia.org and the pictures in them, seen in December 2026.
"Reconstruction": no likeness made from life is known, so the face follows later tradition or people of that time and place.
"Measured": a face detector compared our bare head with these pictures in the same pose; the numbers are the distance between the two sets of 478 points, in hundredths of the width between the outer corners of the eyes, before and after fitting. For scale: a fitted Washington was 2.8 from Stuart's Washington and 4.1 to 4.4 from portraits of Napoleon. The number is a help, not the judge: where it and the eye disagreed beside the pictures, the eye decided.

| Leader | Article | What was used |
| --- | --- | --- |
| Alexander | Alexander the Great | Alexander Mosaic: hair springing up over the forehead, linen cuirass with a gorgon |
| Askia | Askia Mohammad I | Only his tomb is shown there. Reconstruction: turban and wide indigo robe of the western Sahel |
| Attila the Hun | Attila | Reconstruction after the ancient description quoted there: large head, small eyes, flat nose, thin beard sprinkled with grey; the article's modern rendition for the fur-trimmed pointed cap |
| Augustus Caesar | Augustus | Prima Porta statue and the bust of the young Octavian: forked locks over the forehead, triangular face |
| Boudicca | Boudica | Reconstruction after the ancient description quoted there: a mass of tawny hair, large golden necklace (made a twisted torc), tunic of many colours, thick mantle with a brooch |
| Catherine | Catherine the Great | Rokotov after Roslin, Collot's marble: high powdered hair, small crown on laurel, ermine, chain and ringlets |
| Darius I | Darius the Great | Persepolis relief: battlemented crown, bunched curls, square beard |
| Dido | Dido | Legendary. Reconstruction: Phoenician jewellery, purple veil, disc and crescent of Tanit |
| Elizabeth | Elizabeth I | Darnley portrait, Hilliard's Phoenix/Pelican type: red curls, jewelled caul, ruff, slashed sleeves |
| Gandhi | Mahatma Gandhi | Studio photograph of 1931 |
| Genghis Khan | Genghis Khan | Yuan court album portrait: white hat with neck flaps, looped braids, long thin beard, white robe |
| George Washington | George Washington; George Washington (Houdon) | Gilbert Stuart's Williamstown and Gibbs-Channing-Avery portraits, and Houdon's plaster bust of 1786, made from a mask of his face. Proportions measured from all three (`likeness.py`): 3.65 as first set by hand, 3.32 fitted. The fitted head looked gaunt beside Stuart, so jaw, flesh, nose and lids were then set by eye beside the pictures; that head measures 3.92. Broad jaw, long broad nose, heavy lids, thin closed mouth, age 64 |
| Gustavus Adolphus | Gustavus Adolphus | Portrait attributed to Hoefnagel: receding fair hair, pointed beard, lace collar over armour, blue sash |
| Haile Selassie | Haile Selassie | Photograph in full dress |
| Harald Bluetooth | Harald Bluetooth | Curmsun disc for his piety. Reconstruction: beard, fur-lined cloak, ring brooch and cross of a 10th century Danish king |
| Harun al-Rashid | Harun al-Rashid | Köckert's painting and later drawings. Reconstruction: black robe and turban of the Abbasids with inscribed bands |
| Hiawatha | Hiawatha | The league's wampum belt. Reconstruction: feathered cap with three upright eagle feathers, deerskin |
| Isabella | Isabella I of Castile | Anonymous portrait of about 1490, Juan de Flandes: auburn hair, white veil, cross pendant, square neckline |
| Kamehameha I | Kamehameha I | Louis Choris' portrait of 1816 for the face; feather helmet and cloak shown in the article |
| Maria Theresa | Maria Theresa | Van Meytens: powdered hair with a diadem, blue dress, red mantle with ermine |
| Montezuma I | Moctezuma I | No likeness exists: the codices draw every ruler alike. Codex Mendoza and a second codex picture shown there for the pointed turquoise diadem with a red knot, nose ornament, knotted cloak, thin chin beard. Reconstruction: a Nahua man of about fifty, broad cheekbones, strong curved nose |
| Napoleon | Napoleon | David's study portrait (1812), Ingres' First Consul: short brown hair, blue coat with white facings, epaulettes, orders; hat worn sideways. Proportions measured from both: 3.34 as first set by hand, 2.58 fitted. The full cheeks and chin of the man of 42 in David's picture, larger eyes and the forelock are set by eye beside the pictures: the measure cannot see fat, and that head measures 3.27 |
| Nebuchadnezzar II | Nebuchadnezzar II | Tower of Babel stele and Ishtar Gate: conical royal cap, dressed beard. Reconstruction |
| Oda Nobunaga | Oda Nobunaga | Portrait at the top of the article: shaven crown and topknot, thin moustache, green sleeveless coat with the quince crest |
| Otto von Bismarck | Otto von Bismarck | Photograph of 1885 |
| Pacal | Kʼinich Janaabʼ Pakal | Stucco head from his tomb: long skull and nose, swept plumes; the jade of his burial |
| Pachacuti | Pachacuti | Brooklyn Museum portrait of the Inca kings: royal fringe, gold plate with feathers, ear discs, patterned tunic. Reconstruction |
| Ramesses II | Ramesses II | British Museum colossus: striped headcloth, cobra, false beard |
| Ramkhamhaeng | Ram Khamhaeng | Statues shown there: tiered pointed crown, bare chest with sash and collar. Reconstruction |
| Sejong | Sejong the Great | Government standard portrait: winged black silk cap, red robe with gold dragon medallions. Reconstruction |
| Suleiman I | Suleiman the Magnificent | Portrait from Titian's circle and an Ottoman miniature: towering turban, thin face, hooked nose |
| Theodora | Theodora (wife of Justinian I) | San Vitale mosaic: jewelled crown with hanging pearls, great collar, purple cloak |
| William of Orange | William the Silent | Portrait by Adriaen Thomasz. Key: skullcap, ruff, short beard, dark doublet with gold |
| Wu Zetian | Wu Zetian | No picture from life. Later paintings and a statue shown there, and the Vairocana of Longmen, by tradition carved with her features: broad forehead, full cheeks, long eyes, small mouth. Reconstruction: a court lady of about fifty, powdered and rouged, high Tang hairdress, painted flower on the brow. Measuring from the statue was tried and dropped: seen from below, it gave a pinched face |

Checked against general knowledge rather than a picture: details of dress without a source in the last column.

## How each face was set

Every painting was judged beside the faces cut from its reference pictures, at the same size (sheets in `docs/ios-port/screenshots/portraits/faces-*-beside-references.jpg`).
"Measured" numbers are distances to each picture before → after fitting, in the unit explained above. A fit taken "at .5" is half of what the measurement asked for:
the whole of it gave a face that was closer in the numbers and stranger to the eye (eyes pushed up under the brow, a long chin), which several fits shared and is therefore the tool's error, not the person.

| Leader | Likeness | Bones | Flesh, hair, lids |
| --- | --- | --- | --- |
| George Washington | from life (Stuart, Houdon's mask) | by eye beside the pictures, starting from the fit | broad jaw, flat wide mouth with the lower lip held in, hair puffed over the ears, ruddy cheeks on pale skin |
| Napoleon | from life (David, Ingres) | by eye alone: broad face, eyes set wide with room under the brow, short straight nose, small firm mouth, round strong chin, a short lower face. The fit (3.34 → 2.58) hooded the eyes and drooped their corners, and is not used | the man of about forty in David's picture: full, pale and smooth, so no creases and matte skin; a soft brow well clear of the upper lid; dark hair, the lock falling on the forehead from under a full-size hat worn level and low on the brow, locks brushed forward over the ears |
| Otto von Bismarck | photographs | measured, 5.31 4.91 → 3.17 3.52 | by eye |
| Gandhi | photographs | measured, 5.54 5.41 7.02 → 3.19 6.80 4.76 (the three pictures disagree: he smiles in one and looks down in another), taken at .75 | brow raised and lines softened: the fit read his smile lines as a frown |
| Haile Selassie | photographs | measured, 6.24 6.69 → 4.45 5.36 | by eye |
| Elizabeth | painted from life (Darnley type) | measured, 4.46 3.85 4.15 → 2.80 2.95 3.33 | by eye; she was 42 in the Darnley portrait, so few lines and matte, powdered skin |
| Catherine | painted from life | measured from one picture, 3.39 → 2.19 | by eye |
| Maria Theresa | painted from life | measured from one picture, 5.83 → 4.05 | by eye |
| Isabella | painted in her lifetime | measured, 6.10 6.67 → 2.53 2.86, taken at .45 | full cheeks and chin and heavy lids by eye: the measure cannot see fat and made her gaunt |
| Gustavus Adolphus | painted from life | measured, 3.56 4.60 → 2.92 3.99, taken at .5 | by eye |
| Kamehameha I | painted from life (Choris, 1816) | measured, 4.83 6.14 4.54 → 3.76 3.23 3.15 | by eye |
| Augustus Caesar | idealised statues of his lifetime | measured, 7.46 3.43 4.27 → 5.36 3.48 2.80, taken at .5 | by eye |
| Ramesses II | idealised colossus | measured from one statue, 6.35 → 1.53 | by eye |
| Oda Nobunaga | stylised portraits of his time | measured, 4.88 6.08 → 3.97 4.51, taken at .5: the pictures are drawn in line, and the whole fit bent the nose | by eye |
| William of Orange | painted from life (Key, about 1579) | by eye beside the picture: long gaunt face, long nose, eyes sunk under heavy lids | sallow, lined, dark hair and a beard going grey, as Key shows him near fifty |
| Suleiman I | European and Ottoman portraits of his time | by eye: long thin face, hooked nose | by eye |
| Theodora | the San Vitale mosaic, made in her lifetime | by eye: long oval, large eyes, small mouth | by eye |
| Genghis Khan | posthumous court portrait | by eye | by eye |
| Sejong, Pacal | a modern standard portrait; a stucco head from the tomb | by eye | by eye |
| Alexander | damaged mosaic in near profile, later busts | by eye; measuring was not possible | by eye |
| Wu Zetian, Montezuma I, and all others | no likeness | reconstruction, plausible for the time, place and age | — |
