# Cities with a character of their own

Every city differs from the next: its name and place decide layout, street direction, roof and wall colours, the building on the main square, gates,
trees and small landmarks (`CityCharacter`). That is the same at every load, and a growing city keeps its houses.

Cities named in `android/assets/Models3D/CityTraits.json` also get what the real place is known for. All of it is modelled by us as a *type* (a bell
tower, a stepped pyramid), not after photographs.

**How the facts were checked.** The list was written from general knowledge, then each city was looked up through web searches limited to
en.wikipedia.org (December 2026). We read what the search returned from the articles, not the whole articles. *Verified*: the main landmark is real, in
that city, and stands from the era shown. *Partly*: something in the row was not confirmed or fits our model only loosely. *No*: nothing found.
General things (palms, gardens, markets, harbours, river bridges) were mostly not looked up one by one. Sources and remarks:
`tools/buildings3d/city_sources.json`; after an edit run `python3 tools/buildings3d/citydoc.py`.

**Two rules.** No landmark stands before its era; it goes again only if it was lost while the city lived on (Dublin's pillar, Graz's castle). And a
city does not show for free what looks like the wonder it is home to: no clock tower in London, no walled palace court in Beijing (only the hall every East Asian capital has), no red citadel in Moscow, no
Gothic cathedral in Paris, no clay mosque in Djenne, no circus in Rome.

**Format**, by name of the city: `layout` (Grid, Winding, Radial, Strung, Quarters; may be left out), `touches` (models `touch/...` from
`tools/buildings3d/touches.py`), `note`. `name@4` stands from era 4 on, `name@0-3` from era 0 to 3. A mod can bring `jsons/CityTraits.json` in the same
format; its entries replace ours. A renamed city goes by its new name.

**Only where the land has it:** bridge needs a river; mole and causeway the sea; canal and ghats either; castle, fort, rock-temple and terraces a hill. A city
that has built a wonder does not also get the lesser model of the same kind (`CityCharacter.WONDER_INSTEAD`).

**Seen.** Each of these cities, on fitting land, in the sheets `screenshots/3d-buildings/homage-*.jpg` (by culture, Industrial era;
`homage-late-landmarks.jpg` for what comes later). The first glance is set by the square: its size, colour and what stands at its back differ from town
to town, a palace stands only in the capitals of nations. `same-size-before-after.jpg` has six Roman towns of the same size.

## Nations

| City | Layout | Landmarks | Recalls | Checked | Source |
|---|---|---|---|---|---|
| Babylon | grid | ziggurat@0, palms, bridge@0 | Etemenanki, the great ziggurat; date groves; the bridge over the Euphrates | verified | [article](https://en.wikipedia.org/wiki/Etemenanki) |
| Dur-Kurigalzu |  | ziggurat@0 | The ziggurat of Aqar Quf | verified | [article](https://en.wikipedia.org/wiki/Dur-Kurigalzu) |
| Nippur |  | ziggurat@0 | Ziggurat of Enlil at the Ekur | verified | [article](https://en.wikipedia.org/wiki/Ekur) |
| Borsippa |  | ziggurat@0, pond | Ziggurat of Nabu | verified | [article](https://en.wikipedia.org/wiki/Borsippa) |
| Athens | winding | rock-temple, stage | The Acropolis above the town and the theatre on its slope | verified | [article](https://en.wikipedia.org/wiki/Old_Temple_of_Athena) |
| Sparta | quarters | shrine@0, stage@1 | Five villages, long unwalled; Artemis Orthia and theatre | verified | [article](https://en.wikipedia.org/wiki/Sanctuary_of_Artemis_Orthia) |
| Corinth |  | mole, rock-temple@1 | Harbours on the isthmus; the height of Acrocorinth | verified | [article](https://en.wikipedia.org/wiki/Temple_of_Aphrodite_at_Acrocorinth) |
| Argos |  | stage@1, rock-temple | Theatre cut into the hill below the Larisa | partly | [article](https://en.wikipedia.org/wiki/Argos,_Peloponnese) |
| Knossos | winding | mole@0 | Winding Minoan town; its harbour at Amnisos | partly | [article](https://en.wikipedia.org/wiki/Amnisos) |
| Mycenae | winding | rock-temple@0 | Bronze Age hill citadel; a temple stood on top later | partly | [article](https://en.wikipedia.org/wiki/Mycenae) |
| Beijing | grid | pagoda@2, drum-tower@2 | Everything on one axis: the Drum Tower (1272) | verified | [article](https://en.wikipedia.org/wiki/Drum_Tower_and_Bell_Tower_of_Beijing) |
| Shanghai | strung | tv-tower@7, stepped-skyscraper@5, gabled-row@4 | The Bund along the river; the Pearl tower | verified | [article](https://en.wikipedia.org/wiki/Oriental_Pearl_Tower) |
| Guangzhou |  | pagoda@2, tv-tower@7 | Flower Pagoda (1097) of the Six Banyan Temple; Canton Tower (2010) | verified | [article](https://en.wikipedia.org/wiki/Temple_of_the_Six_Banyan_Trees) |
| Nanjing | winding | drum-tower@2, garden | City walls and the Drum Tower (1382) | verified | [article](https://en.wikipedia.org/wiki/Drum_Tower_of_Nanjing) |
| Xian | grid | pagoda@2, drum-tower@2 | Wild Goose Pagoda; bell and drum towers; the grid of Chang'an | verified | [article](https://en.wikipedia.org/wiki/Bell_Tower_of_Xi%27an) |
| Chengdu |  | garden, pagoda@2 | Teahouse gardens and temples | verified | [article](https://en.wikipedia.org/wiki/Baoguang_Temple) |
| Thebes | strung | obelisks@0, palms | Pylons, obelisks and the avenue of sphinxes at Karnak and Luxor | verified | [article](https://en.wikipedia.org/wiki/Karnak) |
| Memphis | strung | palms, colonnade@0 | White walls among palms on the Nile; pillared hall of the temple of Ptah | verified | [article](https://en.wikipedia.org/wiki/Memphis,_Egypt) |
| Heliopolis |  | obelisk@0, obelisks@0 | City of the sun; Senusret I's obelisk still stands | verified | [article](https://en.wikipedia.org/wiki/On_%28Ancient_Egypt%29) |
| Elephantine | strung | palms, shrine@0 | Island town at the first cataract | verified | [article](https://en.wikipedia.org/wiki/Elephantine) |
| Alexandria | grid | mole@1, column@1, colonnade@1 | Greek grid, the harbour causeway, Pompey's Pillar | verified | [article](https://en.wikipedia.org/wiki/Heptastadion) |
| Pi-Ramesses |  | obelisks@0, pond@0 | Residence of Ramesses with lakes and obelisks | verified | [article](https://en.wikipedia.org/wiki/Pi-Ramesses) |
| London | winding | bridge, dome-church@3 | River bridge and the great dome of St Paul's (1710) | verified | [article](https://en.wikipedia.org/wiki/St_Paul's_Cathedral) |
| York | winding | church@2 | The Minster in crooked medieval lanes | verified | [article](https://en.wikipedia.org/wiki/York_Minster) |
| Nottingham |  | castle@2-3, stalls | Castle on its rock (razed 1651); the old market square | verified | [article](https://en.wikipedia.org/wiki/Nottingham_Castle) |
| Hastings | strung | castle@2, mole | Norman castle on the cliff above the beach | verified | [article](https://en.wikipedia.org/wiki/Hastings_Castle) |
| Canterbury |  | church@2 | The cathedral | verified | [article](https://en.wikipedia.org/wiki/Canterbury_Cathedral) |
| Coventry |  | church@2, chimneys@4 | The cathedral; workshops of the motor age | verified | [article](https://en.wikipedia.org/wiki/Coventry_Cathedral) |
| Paris | radial | bridge, arch@4, garden | River bridges, the Arc de Triomphe (1836), gardens | verified | [article](https://en.wikipedia.org/wiki/Arc_de_Triomphe) |
| Orleans |  | church@2, bridge@2 | Cathedral (1278) and the bridge over the Loire | verified | [article](https://en.wikipedia.org/wiki/George_V_Bridge,_Orl%C3%A9ans) |
| Lyon | strung | bridge@2, church@2 | Two rivers; cathedral (1180) and medieval Rhone bridge | verified | [article](https://en.wikipedia.org/wiki/Bridges_of_Lyon) |
| Troyes | winding | church@2, gabled-row@3 | Timbered fair town | verified | [article](https://en.wikipedia.org/wiki/Troyes) |
| Tours |  | bridge@4, church@2 | Bridge over the Loire, cathedral | verified | [article](https://en.wikipedia.org/wiki/Tours_Cathedral) |
| Marseille | winding | mole, star-fort@3 | The old harbour and the forts at its mouth (1660) | verified | [article](https://en.wikipedia.org/wiki/Fort_Saint-Jean_%28Marseille%29) |
| Moscow | radial | onion-church@3, onion-church@3 | Gilded and painted domes; rings of streets | partly | [article](https://en.wikipedia.org/wiki/Moscow_Kremlin_Wall) |
| St. Petersburg | grid | canal@3, column@4, star-fort@3 | Canals, the Alexander Column, the Peter and Paul Fortress | verified | [article](https://en.wikipedia.org/wiki/Peter_and_Paul_Fortress) |
| Novgorod | quarters | onion-church@2, bridge@2 | St Sophia; two halves joined by the bridge over the Volkhov | verified | [article](https://en.wikipedia.org/wiki/Veliky_Novgorod) |
| Rostov |  | onion-church@3, pond | Domed churches of the kremlin above Lake Nero | verified | [article](https://en.wikipedia.org/wiki/Rostov_Kremlin) |
| Yaroslavl | radial | onion-church@3 | Churches at the ends of radial streets | verified | [article](https://en.wikipedia.org/wiki/Yaroslavl) |
| Yekaterinburg | grid | chimneys@3, pond@3 | Ironworks town around its dam pond | verified | [article](https://en.wikipedia.org/wiki/Yekaterinburg) |
| Rome | winding | aqueduct@1, arch@1, dome-church@3 | Aqueducts and arches; later the domes of the churches | verified | [article](https://en.wikipedia.org/wiki/Aqua_Appia) |
| Antium | strung | mole@1 | Harbour and seaside villas | verified | [article](https://en.wikipedia.org/wiki/Antium) |
| Cumae |  | rock-temple@0 | Temples on the acropolis above the sea | verified | [article](https://en.wikipedia.org/wiki/Cumae) |
| Neapolis | grid | stage@1, mole@0 | Greek grid, the theatre, the harbour | verified | [article](https://en.wikipedia.org/wiki/Archaeological_sites_in_Naples) |
| Ravenna |  | dome-church@1, canal@1 | Early domed buildings; in antiquity a lagoon city of canals | partly | [article](https://en.wikipedia.org/wiki/Ravenna) |
| Arretium |  | campanile@2 | Romanesque bell tower of the Pieve | verified | [article](https://en.wikipedia.org/wiki/Arezzo) |
| Mecca | radial | arcaded-court@2 | A great arcaded court with streets running towards it | verified | [article](https://en.wikipedia.org/wiki/Masjid_al-Haram) |
| Medina |  | arcaded-court@2, palms | The Prophet's Mosque (622) in its palm oasis | verified | [article](https://en.wikipedia.org/wiki/Prophet's_Mosque) |
| Damascus | winding | colonnade@1, arcaded-court@2 | The Street called Straight; the court of the Umayyad Mosque | verified | [article](https://en.wikipedia.org/wiki/Straight_Street) |
| Baghdad | radial | mosque@2, bazaar@2 | The Round City | verified | [article](https://en.wikipedia.org/wiki/History_of_Baghdad) |
| Najran |  | palms | Oasis town | partly | [article](https://en.wikipedia.org/wiki/Najran) |
| Kufah | grid | arcaded-court@2 | Garrison town around its Great Mosque (638) | partly | [article](https://en.wikipedia.org/wiki/Great_Mosque_of_Kufa) |
| Washington | radial | obelisk@4, park@4 | The obelisk and the Mall; avenues radiating over a grid | verified | [article](https://en.wikipedia.org/wiki/Washington_Monument) |
| New York | grid | park@4, stepped-skyscraper@5, stepped-skyscraper@6, bridge@4 | Grid, Central Park (1858), Brooklyn Bridge, setback towers | verified | [article](https://en.wikipedia.org/wiki/Central_Park) |
| Boston | winding | dome-church@4, park | Crooked streets and the Common | verified | [article](https://en.wikipedia.org/wiki/Massachusetts_State_House) |
| Philadelphia | grid | clock-tower@4, garden | Penn's grid with its squares; the State House tower (1753) | verified | [article](https://en.wikipedia.org/wiki/Independence_Hall) |
| Atlanta | quarters | park, stepped-skyscraper@6 | City in a forest | partly | [article](https://en.wikipedia.org/wiki/Atlanta) |
| Chicago | grid | stepped-skyscraper@5, twin-towers@6 | Birthplace of the skyscraper on a grid | verified | [article](https://en.wikipedia.org/wiki/Marina_City) |
| Kyoto | grid | pagoda@2, torii@2, garden | Grid of Heian; To-ji's pagoda, Fushimi Inari's red gates | verified | [article](https://en.wikipedia.org/wiki/T%C5%8D-ji) |
| Osaka | grid | canal@3, bridge | City of waterways and bridges | verified | [article](https://en.wikipedia.org/wiki/Osaka_Castle) |
| Tokyo | winding | canal@3, tv-tower@6 | Rings of castle moats; Tokyo Tower | verified | [article](https://en.wikipedia.org/wiki/Edo_Castle) |
| Satsuma |  | garden@3 | Samurai gardens at Chiran; Sengan-en garden | verified | [article](https://en.wikipedia.org/wiki/Sengan-en) |
| Kagoshima | strung | torii@4, garden@3 | Sengan-en garden (1658) on the bay; Terukuni Shrine (1882) | verified | [article](https://en.wikipedia.org/wiki/Sengan-en) |
| Nara | grid | pagoda@2, park | Kofuku-ji pagoda (730, rebuilt 1426) and Nara Park | verified | [article](https://en.wikipedia.org/wiki/K%C5%8Dfuku-ji) |
| Delhi | winding | citadel@3, mosque@3, bazaar@3 | The Red Fort, the Friday mosque, the old bazaar | verified | [article](https://en.wikipedia.org/wiki/Jama_Masjid,_Delhi) |
| Mumbai | strung | arch@5, clock-tower@4, mole | Gateway of India (1924); Rajabai clock tower (1878) | verified | [article](https://en.wikipedia.org/wiki/Gateway_of_India) |
| Vijayanagara | quarters | gate-tower@2, colonnade@2 | Temple towers and the long bazaar streets of Hampi | verified | [article](https://en.wikipedia.org/wiki/Virupaksha_Temple,_Hampi) |
| Pataliputra | strung | stupa@1, watchtower@1 | Long Ganges city with timber walls and many towers | verified | [article](https://en.wikipedia.org/wiki/Pataliputra) |
| Varanasi | winding | ghats@3 | River steps, mostly 18th century | verified | [article](https://en.wikipedia.org/wiki/Ghats_in_Varanasi) |
| Agra |  | citadel@3, garden@3 | The red fort and riverside gardens | verified | [article](https://en.wikipedia.org/wiki/Agra_Fort) |
| Berlin | quarters | tv-tower@6, column@4, park | The television tower, the Victory Column in the Tiergarten | verified | [article](https://en.wikipedia.org/wiki/Berlin_Victory_Column) |
| Hamburg | radial | canal, gabled-row@4, belfry@4 | Canals, the Speicherstadt warehouses (1883) and the City Hall tower | verified | [article](https://en.wikipedia.org/wiki/Hamburg_City_Hall) |
| Munich |  | twin-church@3, belfry@5 | Frauenkirche towers (1488); New Town Hall tower (1905) | verified | [article](https://en.wikipedia.org/wiki/New_Town_Hall_%28Munich%29) |
| Cologne | radial | twin-church@4, bridge | Cathedral with two spires; half-circle of the old town by the Rhine | verified | [article](https://en.wikipedia.org/wiki/Cologne_Cathedral) |
| Frankfurt |  | belfry@2, stepped-skyscraper@6, bridge@2 | The Roemer; towers of the banks | partly | [article](https://en.wikipedia.org/wiki/R%C3%B6mer) |
| Essen | quarters | chimneys@4 | Steelworks and collieries | verified | [article](https://en.wikipedia.org/wiki/Krupp_steelworks) |
| Istanbul | winding | mosque@3, bazaar@3, mole | Domes and minarets over the water; the Grand Bazaar (1455) | verified | [article](https://en.wikipedia.org/wiki/Grand_Bazaar,_Istanbul) |
| Edirne |  | mosque@3, bridge@2 | The Selimiye; the Ottoman bridges | verified | [article](https://en.wikipedia.org/wiki/Bridges_of_Edirne) |
| Ankara |  | fort@1, column@1 | Castle on its hill; the Roman column of Julian | verified | [article](https://en.wikipedia.org/wiki/Column_of_Julianus) |
| Bursa | strung | mosque@2, bazaar@3 | Early mosques below the mountain; the silk market | verified | [article](https://en.wikipedia.org/wiki/Koza_Han) |
| Konya |  | mosque@2, garden | Alaeddin Mosque (1155-1235) | verified | [article](https://en.wikipedia.org/wiki/Al%C3%A2eddin_Mosque) |
| Samsun | strung | mole@5 | Black Sea port; no good natural harbour in antiquity | partly | [article](https://en.wikipedia.org/wiki/Port_of_Samsun) |
| Seoul | winding | palace-court@2, drum-tower@2, tv-tower@6 | Gyeongbokgung, Bosingak bell pavilion, tower on Namsan | verified | [article](https://en.wikipedia.org/wiki/Gyeongbokgung) |
| Busan | strung | mole@2 | The harbour | verified | [article](https://en.wikipedia.org/wiki/Port_of_Busan) |
| Jeonju |  | palace-court@2, garden | Old tiled-house town; walled court of the Gyeonggijeon shrine (1410) | partly | [article](https://en.wikipedia.org/wiki/Jeonju_Hanok_Village) |
| Daegu |  | drum-tower, stalls@3 | Gate and herb market | partly | [article](https://en.wikipedia.org/wiki/History_of_Daegu) |
| Pyongyang | strung | drum-tower@2, bridge | Gates above the Taedong | verified | [article](https://en.wikipedia.org/wiki/Taedongmun) |
| Kaesong |  | palace-court@2-2, drum-tower@2 | Goryeo palace (burnt 1361) and the South Gate (1394) | verified | [article](https://en.wikipedia.org/wiki/Manwoldae) |
| Onondaga |  | park | Council town in the woods | partly | [article](https://en.wikipedia.org/wiki/Onondaga_%28village%29) |
| Persepolis | grid | colonnade@0, garden | The columned halls on their terrace | verified | [article](https://en.wikipedia.org/wiki/Apadana) |
| Parsagadae | quarters | garden@0 | The royal garden of Cyrus, divided in four | verified | [article](https://en.wikipedia.org/wiki/Pasargadae) |
| Susa |  | ziggurat@0, palms | Old Elamite capital | verified | [article](https://en.wikipedia.org/wiki/Battle_of_Susa) |
| Ecbatana | radial | fort@0 | Said to have had seven rings of walls | verified | [article](https://en.wikipedia.org/wiki/Ecbatana) |
| Tarsus |  | arch@1 | Cleopatra's Gate, probably rebuilt in the Middle Ages | partly | [article](https://en.wikipedia.org/wiki/Cleopatra%27s_Gate) |
| Gordium |  | mound@0 | Great burial mounds | verified | [article](https://en.wikipedia.org/wiki/Gordion) |
| Honolulu | strung | marae@2-4, palms, mole@4 | Heiau temple platforms; later the harbour | verified | [article](https://en.wikipedia.org/wiki/Heiau) |
| Samoa |  | palms, mound@2 | Villages under palms; Pulemelei stone mound | partly | [article](https://en.wikipedia.org/wiki/Pulemelei_Mound) |
| Tonga |  | marae@2, palms | Stone-faced royal tomb platforms (langi) at Mu'a | verified | [article](https://en.wikipedia.org/wiki/Langi_%28burial%29) |
| Nuku Hiva |  | marae, palms | Valleys with ancient sites; stone platforms typical of islands | partly | [article](https://en.wikipedia.org/wiki/Hatihe'u) |
| Raiatea |  | marae@2, palms | Taputapuatea, the most sacred marae | verified | [article](https://en.wikipedia.org/wiki/Taputapuatea_marae) |
| Sukhothai | grid | spired-stupa@2, pond@2 | Lotus-bud stupas among moats and ponds | verified | [article](https://en.wikipedia.org/wiki/Sukhothai_Historical_Park) |
| Si Satchanalai |  | spired-stupa@2 | Rows of stupas at Wat Chedi Chet Thaeo | verified | [article](https://en.wikipedia.org/wiki/Si_Satchanalai_Historical_Park) |
| Lampang |  | stupa@2 | Temple compound of Lampang Luang and its bell chedi | verified | [article](https://en.wikipedia.org/wiki/Wat_Phra_That_Lampang_Luang) |
| Phitsanulok |  | spired-stupa@2 | Khmer-style prang of Wat Phra Si Rattana Mahathat | verified | [article](https://en.wikipedia.org/wiki/Wat_Phra_Si_Rattana_Mahathat) |
| Kamphaeng Pet |  | stupa@2 | Laterite-walled town with Sri Lankan style chedis | partly | [article](https://en.wikipedia.org/wiki/Kamphaeng_Phet_Historical_Park) |
| Madrid | radial | arch@4, park, fountain | Puerta de Alcala (1778), the Retiro, streets meeting at the Sol | verified | [article](https://en.wikipedia.org/wiki/Puerta_de_Alcal%C3%A1) |
| Barcelona | grid | column@4, church@2, mole | The Eixample grid, the Columbus column at the harbour | verified | [article](https://en.wikipedia.org/wiki/Columbus_Monument,_Barcelona) |
| Seville | winding | campanile@2, garden@2 | The Giralda; palace gardens | verified | [article](https://en.wikipedia.org/wiki/Giralda) |
| Cordoba | winding | arcaded-court@2, bridge@1 | The mosque's court of oranges; the Roman bridge | verified | [article](https://en.wikipedia.org/wiki/Mosque%E2%80%93Cathedral_of_C%C3%B3rdoba) |
| Toledo | winding | castle@1, church@2, bridge@1 | Alcazar and cathedral on the hill above the river | verified | [article](https://en.wikipedia.org/wiki/Toledo_Cathedral) |
| Santiago |  | twin-church@4 | Two towers of the cathedral | verified | [article](https://en.wikipedia.org/wiki/Santiago_Metropolitan_Cathedral) |
| Gao |  | clay-mosque@3 | Tomb of Askia and the clay mosques | verified | [article](https://en.wikipedia.org/wiki/Tomb_of_Askia) |
| Tombouctu | winding | clay-mosque@2 | Djinguereber and Sankore, mosques of clay | verified | [article](https://en.wikipedia.org/wiki/Djinguereber_Mosque) |
| Jenne | winding | stalls@2, pond | Island town of clay; the weekly market, a custom from the Middle Ages | verified | [article](https://en.wikipedia.org/wiki/Djenn%C3%A9) |
| Kumbi Saleh | quarters | clay-mosque@2 | Twin towns; the excavated mosque is dry stone plastered in mud | partly | [article](https://en.wikipedia.org/wiki/Koumbi_Saleh) |
| Karakorum | grid | palace-court@2, stupa@3 | The khan's palace; later the stupas of Erdene Zuu (1585) | verified | [article](https://en.wikipedia.org/wiki/Erdene_Zuu_Monastery) |
| Beshbalik |  | stupa@2 | Uighur city with Buddhist temples | partly | [article](https://en.wikipedia.org/wiki/Beshbalik) |
| Turfan |  | minaret-tower@4, palms | Oasis; the Emin Minaret | verified | [article](https://en.wikipedia.org/wiki/Emin_Minaret) |
| Old Sarai | quarters | mosque@2, bazaar@2 | Batu's Golden Horde capital on the Volga; destroyed | verified | [article](https://en.wikipedia.org/wiki/Sarai_%28city%29) |
| New Sarai | quarters | mosque@2, bazaar@2 | Golden Horde capital with good markets; sacked 1502 | verified | [article](https://en.wikipedia.org/wiki/Sarai_%28city%29) |
| Tenochtitlan | grid | step-pyramid@2, canal@2, causeway@2 | The great temple; canals and causeways where there is water | verified | [article](https://en.wikipedia.org/wiki/Tenochtitlan) |
| Teotihuacan | strung | step-pyramid@1, step-pyramid@1 | Avenue of the Dead with its pyramids | verified | [article](https://en.wikipedia.org/wiki/Pyramid_of_the_Sun) |
| Tlatelolco |  | stalls@2, step-pyramid@2 | The great market | verified | [article](https://en.wikipedia.org/wiki/Tlatelolco_%28archaeological_site%29) |
| Texcoco |  | garden@2, step-pyramid@2 | Nezahualcoyotl's hill gardens at Texcotzingo | verified | [article](https://en.wikipedia.org/wiki/Texcotzingo) |
| Tlaxcala | quarters | step-pyramid@2 | Four allied towns; temple platform at Tizatlan | partly | [article](https://en.wikipedia.org/wiki/Tizatlan) |
| Calixtlahuaca |  | step-pyramid@2 | Temples and terraces on the hillside | partly | [article](https://en.wikipedia.org/wiki/Calixtlahuaca) |
| Cuzco | radial | terraces, garden | Lines running out from the Sun Temple; terraces above | verified | [article](https://en.wikipedia.org/wiki/Ceque_system) |
| Tiwanaku | grid | mound@1 | Akapana platform and sunken courts | verified | [article](https://en.wikipedia.org/wiki/Akapana) |
| Machu | strung | terraces@2 | Inca terraces on the ridge, mid 15th century | verified | [article](https://en.wikipedia.org/wiki/Machu_Picchu) |
| Ollantaytambo | grid | terraces@3 | Terraced 'fortress' temple hill above the town | verified | [article](https://en.wikipedia.org/wiki/Ollantaytambo) |
| Copenhagen |  | canal@3, star-fort@3, gabled-row | Nyhavn, the Citadel | verified | [article](https://en.wikipedia.org/wiki/Kastellet,_Copenhagen) |
| Aarhus |  | church@2, mole | Cathedral by the harbour | verified | [article](https://en.wikipedia.org/wiki/Aarhus_Cathedral) |
| Kaupang | strung | mole@2 | Viking trading place on the shore, c. 800-950 | verified | [article](https://en.wikipedia.org/wiki/Kaupang) |
| Ribe | winding | church@2 | The oldest town, its cathedral | verified | [article](https://en.wikipedia.org/wiki/Ribe_Cathedral) |
| Viborg |  | twin-church@2 | Granite cathedral with two towers | verified | [article](https://en.wikipedia.org/wiki/Viborg_Cathedral) |
| Tunsberg |  | castle@2-3 | Castle on the rock above the town | verified | [article](https://en.wikipedia.org/wiki/T%C3%B8nsberg_Fortress) |
| Attila's Court | quarters | watchtower@1 | Timber palace in a walled compound, as Priscus described it | partly | [article](https://en.wikipedia.org/wiki/Attila) |
| Amsterdam | radial | canal@3, gabled-row@3, belfry@3 | Rings of canals, gabled merchants' houses | verified | [article](https://en.wikipedia.org/wiki/Royal_Palace_of_Amsterdam) |
| Rotterdam |  | canal, stepped-skyscraper@7 | Harbour basins; modern towers | partly | [article](https://en.wikipedia.org/wiki/Delftse_Poort) |
| Utrecht |  | campanile@2, canal | Dom tower, free-standing since 1674; canals | verified | [article](https://en.wikipedia.org/wiki/Dom_Tower_of_Utrecht) |
| Groningen | radial | campanile@3, canal | The Martini tower, built mainly 1469-1482 | verified | [article](https://en.wikipedia.org/wiki/Martinitoren) |
| Breda |  | church@2, star-fort@3 | Great church, fortress town | verified | [article](https://en.wikipedia.org/wiki/Grote_Kerk_%28Breda%29) |
| Nijmegen |  | bridge@5, church@2 | St Stephen's church (1273); the Waal bridge (1936) | verified | [article](https://en.wikipedia.org/wiki/Waalbrug) |
| Stockholm | quarters | belfry@5, mole | Town on islands; the tower of the town hall | verified | [article](https://en.wikipedia.org/wiki/Stockholm_City_Hall) |
| Sigtuna | strung | church@2 | One long street by the lake | verified | [article](https://en.wikipedia.org/wiki/St._Mary%27s_Church,_Sigtuna) |
| Helsinki | grid | dome-church@4, star-fort@3 | White cathedral (1852); Suomenlinna sea fortress (1748) | verified | [article](https://en.wikipedia.org/wiki/Suomenlinna) |
| Birka |  | mole@2, mound@2 | Viking harbour and grave mounds | verified | [article](https://en.wikipedia.org/wiki/Birka) |
| Uppsala |  | twin-church@3, mound@1 | Cathedral; the royal mounds | verified | [article](https://en.wikipedia.org/wiki/Uppsala_Cathedral) |
| Gothenburg | grid | canal@3, star-fort@3 | Dutch canals and redoubts | verified | [article](https://en.wikipedia.org/wiki/Fortifications_of_Gothenburg) |
| Vienna | radial | church@2, park@4, dome-church@3 | St Stephen's, ring road and parks, Baroque dome | verified | [article](https://en.wikipedia.org/wiki/St._Stephen%27s_Cathedral,_Vienna) |
| Salzburg | winding | castle@2, dome-church@3 | Fortress above the cathedral | verified | [article](https://en.wikipedia.org/wiki/Salzburg_Cathedral) |
| Graz |  | clock-tower@3, castle@2-4 | Clock tower on the Schlossberg | verified | [article](https://en.wikipedia.org/wiki/Schlossberg_%28Graz%29) |
| Linz | strung | bridge, chimneys@5 | Danube bridge; steelworks begun 1938 | verified | [article](https://en.wikipedia.org/wiki/Voestalpine) |
| Klagenfurt | grid | canal@3, fountain@3 | Lend Canal to the lake (1527); the dragon fountain (1590s) | verified | [article](https://en.wikipedia.org/wiki/Lindwurmbrunnen) |
| Bregenz |  | mole@4 | Lakeside harbour | verified | [article](https://en.wikipedia.org/wiki/Bregenz) |
| Carthage | grid | mole, rock-temple | Double harbour, the height of Byrsa | partly | [article](https://en.wikipedia.org/wiki/Byrsa) |
| Utique |  | mole | Harbour town, later silted up by the Medjerda | verified | [article](https://en.wikipedia.org/wiki/Utica,_Tunisia) |
| Hippo Regius |  | mole@1, stage@1 | Seaport and Roman theatre | verified | [article](https://en.wikipedia.org/wiki/Hippo_Regius) |
| Gades | strung | mole@0 | Town on small islands off the coast | verified | [article](https://en.wikipedia.org/wiki/C%C3%A1diz) |
| Saguntum | strung | fort@1, stage@1 | Fortress along the ridge, theatre below | verified | [article](https://en.wikipedia.org/wiki/Sagunto_Roman_theatre) |
| Carthago Nova |  | mole@1, stage@1 | Great natural harbour, Roman theatre | verified | [article](https://en.wikipedia.org/wiki/Roman_Theatre_%28Cartagena%29) |
| Constantinople | winding | circus@1-2, aqueduct@1, mole | Hippodrome, aqueduct, the chained harbour | verified | [article](https://en.wikipedia.org/wiki/Hippodrome_of_Constantinople) |
| Adrianople |  | bridge@2 | Bridge of the emperor Michael VIII (13th century) | verified | [article](https://en.wikipedia.org/wiki/Gazi_Mihal_Bridge) |
| Nicaea | grid | dome-church@2 | Walled grid; Hagia Sophia, seat of the 787 council | verified | [article](https://en.wikipedia.org/wiki/Hagia_Sophia,_%C4%B0znik) |
| Antioch | strung | colonnade@1 | The great colonnaded street | verified | [article](https://en.wikipedia.org/wiki/Antioch) |
| Varna | strung | mole@0 | Harbour on the Black Sea | partly | [article](https://en.wikipedia.org/wiki/Varna,_Bulgaria) |
| Ohrid | winding | fort@2, dome-church@2 | Samuel's Fortress and old churches by the lake | partly | [article](https://en.wikipedia.org/wiki/Ohrid) |
| Edinburgh | strung | castle@2, clock-tower@5 | Castle rock and the Royal Mile | verified | [article](https://en.wikipedia.org/wiki/Balmoral_Hotel) |
| Dublin |  | bridge, church@2, column@4-6 | Bridges over the Liffey; Nelson's former pillar | verified | [article](https://en.wikipedia.org/wiki/Nelson's_Pillar) |
| Cardiff |  | castle@2, clock-tower@4 | Castle and its clock tower | verified | [article](https://en.wikipedia.org/wiki/Cardiff_Castle) |
| Truro |  | twin-church@5 | Three-spired cathedral | verified | [article](https://en.wikipedia.org/wiki/Truro_Cathedral) |
| Nantes |  | church@2, bridge@2 | Cathedral (begun 1434), islands and bridges of the Loire | verified | [article](https://en.wikipedia.org/wiki/Nantes_Cathedral) |
| Douglas | strung | mole@3 | Bay with its harbour | verified | [article](https://en.wikipedia.org/wiki/Douglas_Harbour) |
| Addis Ababa | quarters | park | New Flower: city named by Empress Taytu | partly | [article](https://en.wikipedia.org/wiki/Addis_Ababa) |
| Harar | winding | minaret-tower@2, bazaar | Walled town of many mosques | verified | [article](https://en.wikipedia.org/wiki/Harar) |
| Adwa |  | church-round | Churches of the town | no | [article](https://en.wikipedia.org/wiki/Aduwa) |
| Lalibela |  | rock-church@2 | Churches cut down into the rock | verified | [article](https://en.wikipedia.org/wiki/Rock-Hewn_Churches,_Lalibela) |
| Gondar |  | fort@3, garden | Castles of the emperors | verified | [article](https://en.wikipedia.org/wiki/Fasil_Ghebbi) |
| Axum |  | stelae@1 | The stelae field | verified | [article](https://en.wikipedia.org/wiki/Obelisk_of_Axum) |
| Palenque | quarters | step-pyramid@2, watchtower@2 | Temples below the hills; the palace tower | verified | [article](https://en.wikipedia.org/wiki/Palenque) |
| Tikal | quarters | step-pyramid@1, step-pyramid@2, pond@1 | Steep temples and reservoirs | verified | [article](https://en.wikipedia.org/wiki/Tikal) |
| Chichen Itza |  | pond, watchtower@2 | The sacred well; the round observatory tower | verified | [article](https://en.wikipedia.org/wiki/El_Caracol,_Chichen_Itza) |
| Uxmal |  | step-pyramid@2 | The Magician's pyramid | verified | [article](https://en.wikipedia.org/wiki/Pyramid_of_the_Magician) |
| Tulum | strung | watchtower@2 | Walled town over the sea | verified | [article](https://en.wikipedia.org/wiki/Tulum) |
| Copan |  | stelae@1, step-pyramid@1 | Carved stelae in the great plaza | verified | [article](https://en.wikipedia.org/wiki/Cop%C3%A1n) |

## City-states

| City | Layout | Landmarks | Recalls | Checked | Source |
|---|---|---|---|---|---|
| Brussels |  | belfry@2, gabled-row@3 | Town hall and guild houses on the Grand Place | verified | [article](https://en.wikipedia.org/wiki/Brussels_Town_Hall) |
| Bucharest | radial | arch@5, park | Arcul de Triumf | verified | [article](https://en.wikipedia.org/wiki/Arcul_de_Triumf) |
| Florence |  | dome-church@2, belfry@2, bridge@2 | The great dome, the Palazzo Vecchio, the old bridge | verified | [article](https://en.wikipedia.org/wiki/Florence_Cathedral) |
| Kabul |  | fort@1, bazaar | Bala Hissar citadel above the old city | verified | [article](https://en.wikipedia.org/wiki/Bala_Hissar,_Kabul) |
| Kathmandu | winding | pagoda@3, stupa@1 | Tiered Taleju temple (1564) and the white Boudha stupa | verified | [article](https://en.wikipedia.org/wiki/Boudha_Stupa) |
| Kuala Lumpur |  | twin-towers@7, mosque@5 | Jamek Mosque (1909); the Petronas Towers (1990s) | verified | [article](https://en.wikipedia.org/wiki/Petronas_Towers) |
| Milan | radial | church@2, citadel@2 | Cathedral (1386) at the centre; the brick Sforza castle | verified | [article](https://en.wikipedia.org/wiki/Sforza_Castle) |
| Monaco |  | castle@2, mole | The fortress rock and the harbour | verified | [article](https://en.wikipedia.org/wiki/Prince's_Palace_of_Monaco) |
| Prague | winding | castle@2, bridge@2, clock-tower@2 | Castle, stone bridge, the clock | verified | [article](https://en.wikipedia.org/wiki/Prague_astronomical_clock) |
| Yerevan | radial | fountain@6 | Pink tuff square with musical fountains | partly | [article](https://en.wikipedia.org/wiki/Republic_Square,_Yerevan) |
| Cape Town | grid | star-fort@3 | The five-pointed castle | verified | [article](https://en.wikipedia.org/wiki/Castle_of_Good_Hope) |
| Manila | grid | star-fort@3, church@3 | Walled Intramuros (1590s); San Agustin church (1607) | verified | [article](https://en.wikipedia.org/wiki/Intramuros) |
| Mogadishu |  | mosque@2, mole | Old mosques by the harbour, such as Fakr ad-Din (1269) | verified | [article](https://en.wikipedia.org/wiki/Fakhr_al-Din_Mosque) |
| Mombasa | winding | star-fort@3 | Fort Jesus (1593-1596) | verified | [article](https://en.wikipedia.org/wiki/Fort_Jesus) |
| Quebec City |  | star-fort@4, castle@4 | Star-shaped citadel and Chateau Frontenac above the river | verified | [article](https://en.wikipedia.org/wiki/Citadelle_of_Quebec) |
| Ragusa | grid | mole@2, campanile@2 | Walled harbour; the bell tower on the main street | verified | [article](https://en.wikipedia.org/wiki/Dubrovnik_Bell_Tower) |
| Rio de Janeiro | strung | aqueduct@3, mole | The Carioca aqueduct | verified | [article](https://en.wikipedia.org/wiki/Carioca_Aqueduct) |
| Sydney |  | park@4, mole@4 | Harbour and the Domain | verified | [article](https://en.wikipedia.org/wiki/The_Domain,_Sydney) |
| Ur | winding | ziggurat@0, palms | The great ziggurat | verified | [article](https://en.wikipedia.org/wiki/Ziggurat_of_Ur) |
| Vancouver | grid | park | Forest park | verified | [article](https://en.wikipedia.org/wiki/Stanley_Park) |
| Venice | winding | canal@2, campanile@2, gabled-row | Canals where the sea is near, and the bell tower | verified | [article](https://en.wikipedia.org/wiki/St_Mark%27s_Campanile) |
| Antwerp |  | church@2, gabled-row@3 | Cathedral spire and guild houses | verified | [article](https://en.wikipedia.org/wiki/Cathedral_of_Our_Lady_%28Antwerp%29) |
| Cahokia |  | mound, mound | Monks Mound and its lesser neighbours | verified | [article](https://en.wikipedia.org/wiki/Monks_Mound) |
| Colombo |  | stupa@6, mole | Harbour and the white stupa at its entrance | partly | [article](https://en.wikipedia.org/wiki/Sambodhi_Chaithya) |
| Genoa | winding | mole, campanile@3 | The old harbour and its tall light, the Lanterna (1543) | verified | [article](https://en.wikipedia.org/wiki/Lighthouse_of_Genoa) |
| Hong Kong | strung | twin-towers@6, clock-tower@5 | Lippo twin towers (1988); the railway clock tower (1915) | verified | [article](https://en.wikipedia.org/wiki/Clock_Tower,_Hong_Kong) |
| Singapore | grid | twin-towers@7, gate-tower@5 | Harbour city; The Gateway towers; Sri Mariamman tower | verified | [article](https://en.wikipedia.org/wiki/The_Gateway_%28Singapore%29) |
| Tyre |  | mole@1, circus@1 | The mole and the great hippodrome | verified | [article](https://en.wikipedia.org/wiki/Siege_of_Tyre_%28332_BC%29) |
| Zanzibar | winding | palms, mole | Stone Town by the harbour | verified | [article](https://en.wikipedia.org/wiki/Stone_Town) |
| Zurich |  | twin-church@3, bridge | Twin towers of the Grossmuenster | verified | [article](https://en.wikipedia.org/wiki/Grossm%C3%BCnster) |
| Almaty | grid | park, tv-tower@6 | Green grid; the tower on Kok-Tobe | verified | [article](https://en.wikipedia.org/wiki/Almaty_Tower) |
| Belgrade |  | fort@1, dome-church@6 | Kalemegdan; Saint Sava's dome | verified | [article](https://en.wikipedia.org/wiki/Church_of_Saint_Sava) |
| Budapest | quarters | castle@2, bridge@4, dome-church@5 | Castle hill, bridges, the domes | partly | [article](https://en.wikipedia.org/wiki/St._Stephen's_Basilica) |
| Hanoi | winding | pond, pagoda@2 | Lakes and the One Pillar Pagoda (1049) | verified | [article](https://en.wikipedia.org/wiki/One_Pillar_Pagoda) |
| M'Banza-Kongo | quarters | park | Royal town under its sacred tree | verified | [article](https://en.wikipedia.org/wiki/Mbanza_Kongo) |
| Sidon |  | mole@0 | Phoenician harbour | verified | [article](https://en.wikipedia.org/wiki/Sidon_Sea_Castle) |
| Valletta | grid | star-fort@3, dome-church@3 | Bastions and domes on a grid | verified | [article](https://en.wikipedia.org/wiki/Fortifications_of_Valletta) |
| Bratislava |  | castle@2, bridge@4 | Square castle over the Danube | verified | [article](https://en.wikipedia.org/wiki/Bratislava_Castle) |
| Geneva |  | church@2, fountain@4 | Cathedral and the fountain in the lake | verified | [article](https://en.wikipedia.org/wiki/Jet_d'Eau) |
| Jerusalem | quarters | dome-shrine@2 | Old city; the golden Dome of the Rock (691) | verified | [article](https://en.wikipedia.org/wiki/Dome_of_the_Rock) |
| La Venta | strung | mound@0 | Olmec clay pyramid | verified | [article](https://en.wikipedia.org/wiki/La_Venta) |
| Lhasa |  | stupa@3, terraces | Chorten gateway below the Potala palace hill | partly | [article](https://en.wikipedia.org/wiki/Pargo_Kaling) |
| Vatican City | radial | dome-church@3, colonnade@3, obelisk@1 | The great dome, colonnades and obelisk | verified | [article](https://en.wikipedia.org/wiki/St._Peter%27s_Square) |
| Wittenberg |  | twin-church@2 | Two towers of the town church | verified | [article](https://en.wikipedia.org/wiki/Stadtkirche_Wittenberg) |

## Left to chance

Among the first four of each nation, these have only the general variation, because I know nothing distinctive about them for certain: Akkad (Babylon), Osininka (Iroquois), Grand River (Iroquois), Akwesasme (Iroquois), Muang Saluang (Siam), Taghaza (Songhai), Hsia (Mongolia).
