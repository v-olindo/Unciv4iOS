# Cities with a character of their own

Every city differs from the next: its name and place decide layout, street direction, roof and wall colours, the building on the main square, gates,
trees and small landmarks (`CityCharacter`). That is the same at every load, and a growing city keeps its houses.

Cities named in `android/assets/Models3D/CityTraits.json` also get what the real place is known for. All of it is modelled by us as a *type* (a bell
tower, a stepped pyramid), from general knowledge and not after photographs.

**Format**, by name of the city: `layout` (Grid, Winding, Radial, Strung, Quarters; may be left out), `touches` (models `touch/...` from
`tools/buildings3d/touches.py`), `note`. `name@4` stands from era 4 on, `name@0-3` from era 0 to 3. A mod can bring `jsons/CityTraits.json` in the same
format; its entries replace ours. A renamed city goes by its new name.

**Only where the land has it:** bridge needs a river; mole and causeway the sea; canal and ghats either; castle, rock-temple and terraces a hill. A city
that has built a wonder does not also get the lesser model of the same kind (`CityCharacter.WONDER_INSTEAD`).

## Nations

| City | Layout | Landmarks | Recalls |
|---|---|---|---|
| Babylon | grid | ziggurat, palms, bridge | Etemenanki, the great ziggurat; date groves; the bridge over the Euphrates |
| Dur-Kurigalzu |  | ziggurat | The ziggurat of Aqar Quf |
| Nippur |  | ziggurat | Ziggurat of Enlil |
| Borsippa |  | ziggurat, pond | Ziggurat of Nabu |
| Athens | winding | rock-temple, stage, column@0-3 | The Acropolis above the town and the theatre on its slope |
| Sparta | quarters | shrine, stage | Five villages without a wall in early times; the theatre |
| Corinth |  | mole, rock-temple | Harbours on the isthmus; the height of Acrocorinth |
| Argos |  | stage, rock-temple | Theatre cut into the hill below the Larisa |
| Knossos | winding | garden, mole | Palace gardens and the harbour |
| Mycenae | winding | rock-temple | Citadel on a hill |
| Beijing | grid | palace-court, pagoda, drum-tower | Everything on one axis: palace, drum tower |
| Shanghai | strung | tv-tower@6, stepped-skyscraper@5, gabled-row@4 | The Bund along the river; the Pearl tower |
| Guangzhou |  | pagoda, tv-tower@7 | Flower Pagoda of the Six Banyan Temple; Canton Tower |
| Nanjing | winding | drum-tower, garden | City gates and the drum tower |
| Xian | grid | pagoda, drum-tower | Wild Goose Pagoda; bell and drum towers; the grid of Chang'an |
| Chengdu |  | garden, pagoda | Teahouse gardens and temples |
| Thebes | strung | obelisks, palms | Pylons, obelisks and the avenue of sphinxes at Karnak and Luxor |
| Memphis | strung | palms, obelisk | White walls among palms on the Nile |
| Heliopolis |  | obelisk, obelisks | City of the sun and its obelisks |
| Elephantine | strung | palms, shrine | Island town at the first cataract |
| Alexandria | grid | mole, column, colonnade | Greek grid, the harbour causeway, Pompey's Pillar |
| Pi-Ramesses |  | obelisks, pond | Residence of Ramesses with lakes and obelisks |
| London | winding | bridge, clock-tower@4, dome-church@3-6 | Bridge over the river; later a clock tower and St Paul's dome |
| York | winding | church | The Minster in crooked medieval lanes |
| Nottingham |  | castle, stalls | Castle on its rock; the old market square |
| Hastings | strung | castle, mole | Norman castle above the beach |
| Canterbury |  | church | The cathedral |
| Coventry |  | church, chimneys@4 | The cathedral; workshops of the motor age |
| Paris | radial | bridge, arch@4, church | Bridges over the river; the star of boulevards around an arch |
| Orleans |  | church, bridge | Cathedral and the bridge over the Loire |
| Lyon | strung | bridge, church | Peninsula between two rivers |
| Troyes | winding | church, gabled-row | Timbered fair town |
| Tours |  | bridge, church | Bridge over the Loire, cathedral |
| Marseille | winding | mole, star-fort@3 | The old harbour and the forts at its mouth |
| Moscow | radial | citadel, onion-church | Red-walled citadel in the middle, rings around it |
| St. Petersburg | grid | canal, column@4, star-fort@3 | Canals, the Alexander Column, the Peter and Paul Fortress |
| Novgorod | quarters | onion-church, bridge | Two halves joined by the bridge over the Volkhov |
| Rostov |  | onion-church, pond | Domes of the kremlin above the lake |
| Yaroslavl | radial | onion-church | Churches at the ends of radial streets |
| Yekaterinburg | grid | chimneys@4, pond | Ironworks town around its dam pond |
| Rome | winding | circus@0-4, aqueduct, dome-church@3, arch | Aqueducts and the great circus; later the domes of the churches |
| Antium | strung | mole | Harbour and seaside villas |
| Cumae |  | rock-temple | Temples on the acropolis above the sea |
| Neapolis | grid | stage, mole | Greek grid, the theatre, the harbour |
| Ravenna |  | dome-church, canal | Early domed churches; a town in lagoons |
| Arretium |  | stage, campanile@2 | Theatre; medieval towers |
| Mecca | radial | arcaded-court | A great arcaded court with streets running towards it |
| Medina |  | arcaded-court, palms | The mosque and its date groves |
| Damascus | winding | colonnade, arcaded-court | The Street called Straight; the court of the Umayyad Mosque |
| Baghdad | radial | mosque, bazaar | The Round City |
| Najran |  | palms, watchtower | Oasis with tower houses |
| Kufah | grid | arcaded-court | Garrison town around its mosque |
| Washington | radial | obelisk@4, park | The obelisk and the Mall; avenues radiating over a grid |
| New York | grid | park@3, stepped-skyscraper@5, stepped-skyscraper@6, bridge | Grid, Central Park, setback towers |
| Boston | winding | dome-church@3, park | Crooked streets and the Common |
| Philadelphia | grid | clock-tower@3, garden | Penn's grid with its squares; the State House tower |
| Atlanta | quarters | park, stepped-skyscraper@6 | City in a forest |
| Chicago | grid | stepped-skyscraper@5, twin-towers@6 | Birthplace of the skyscraper on a grid |
| Kyoto | grid | pagoda, torii, garden | Grid of Heian; five-storey pagoda, red shrine gates |
| Osaka | grid | canal, castle | City of waterways; the castle on its height |
| Tokyo | winding | canal, tv-tower@6, torii | Moats winding outward; the tower |
| Satsuma |  | torii, garden | Samurai gardens of the province |
| Kagoshima | strung | torii, garden | Garden town on the bay |
| Nara | grid | pagoda, park | Pagoda of Kofuku-ji and the deer park |
| Delhi | winding | citadel, mosque, bazaar | The Red Fort, the Friday mosque, the old bazaar |
| Mumbai | strung | arch@5, clock-tower@4, mole | Harbour with its gateway; the university clock tower |
| Vijayanagara | quarters | gate-tower, colonnade | Temple towers and the long bazaar streets of Hampi |
| Pataliputra | strung | stupa, watchtower | Long city by the Ganges behind timber walls and towers |
| Varanasi | winding | ghats, gate-tower | Steps down to the river |
| Agra |  | citadel, garden | The red fort and riverside gardens |
| Berlin | quarters | tv-tower@6, column@4, park | The television tower, the Victory Column in the Tiergarten |
| Hamburg | radial | canal, gabled-row, belfry | Canals and warehouses |
| Munich |  | twin-church, belfry@4 | Twin towers of the Frauenkirche; the town hall |
| Cologne | radial | twin-church, bridge | Cathedral with two spires; half-circle of the old town by the Rhine |
| Frankfurt |  | belfry, stepped-skyscraper@6, bridge | The Roemer; towers of the banks |
| Essen | quarters | chimneys@4 | Steelworks and collieries |
| Istanbul | winding | mosque, bazaar, mole | Domes and minarets over the water; the covered market |
| Edirne |  | mosque, bridge | The Selimiye; the Ottoman bridges |
| Ankara |  | castle, column | Castle on its hill; the Roman column of Julian |
| Bursa | strung | mosque, bazaar | Early mosques below the mountain; the silk market |
| Konya |  | mosque, garden | The shrine of Rumi |
| Samsun | strung | mole | Harbour on the Black Sea |
| Seoul | winding | palace-court, drum-tower, tv-tower@6 | Palace and city gates; the tower on Namsan |
| Busan | strung | mole | The harbour |
| Jeonju |  | palace-court, garden | Old town of tiled houses |
| Daegu |  | drum-tower, stalls | Gate and herb market |
| Pyongyang | strung | drum-tower, bridge | Gates above the Taedong |
| Kaesong |  | palace-court, drum-tower | Palace and south gate of Goryeo |
| Onondaga |  | watchtower | Capital and council fire of the league, behind palisades |
| Persepolis | grid | colonnade, garden | The columned halls on their terrace |
| Parsagadae | quarters | garden | The royal garden, divided in four |
| Susa |  | ziggurat@0-1, palms | Old Elamite capital |
| Ecbatana | radial | castle | Said to have had seven rings of walls |
| Tarsus |  | arch | Cleopatra's Gate |
| Gordium |  | mound | Great burial mounds |
| Honolulu | strung | marae, palms, mole | Temple platforms; later the harbour |
| Samoa |  | palms, marae | Villages under palms |
| Tonga |  | marae, palms | Stone platforms and tombs |
| Nuku Hiva |  | marae, palms | Stone platforms in the valleys |
| Raiatea |  | marae, palms | Taputapuatea, the most sacred marae |
| Sukhothai | grid | spired-stupa, pond | Lotus-bud stupas among moats and ponds |
| Si Satchanalai |  | spired-stupa | Rows of stupas |
| Lampang |  | stupa | Temple compound of Lampang Luang |
| Phitsanulok |  | spired-stupa | Tall tower of Wat Phra Si Rattana Mahathat |
| Kamphaeng Pet |  | spired-stupa | Temples inside its laterite walls |
| Madrid | radial | arch@4, park, fountain | Puerta de Alcala, the Retiro, streets meeting at the Sol |
| Barcelona | grid | column@4, church, mole | The Eixample grid, the Columbus column at the harbour |
| Seville | winding | campanile, garden | The Giralda; palace gardens |
| Cordoba | winding | arcaded-court, bridge | The mosque's court of oranges; the Roman bridge |
| Toledo | winding | castle, church, bridge | Alcazar and cathedral on the hill above the river |
| Santiago |  | twin-church | Two towers of the cathedral |
| Gao |  | clay-mosque | Tomb of Askia and the clay mosques |
| Tombouctu | winding | clay-mosque | Djinguereber and Sankore, mosques of clay |
| Jenne | winding | clay-mosque | Town of clay on its island |
| Kumbi Saleh | quarters | clay-mosque | Twin towns of merchants and king |
| Karakorum | grid | palace-court, stupa | The khan's palace; later the stupas of Erdene Zuu |
| Beshbalik |  | stupa | Uighur city with Buddhist temples |
| Turfan |  | minaret-tower, palms | Oasis; the Emin Minaret |
| Old Sarai | quarters | mosque@2, bazaar | Capital of the Golden Horde |
| New Sarai | quarters | mosque@2, bazaar | Capital of the Golden Horde |
| Tenochtitlan | grid | step-pyramid, canal, causeway | The great temple; canals and causeways where there is water |
| Teotihuacan | strung | step-pyramid, step-pyramid | Avenue of the Dead with its pyramids |
| Tlatelolco |  | stalls, step-pyramid | The great market |
| Texcoco |  | garden, step-pyramid | Gardens of Nezahualcoyotl |
| Tlaxcala | quarters | step-pyramid | Four allied towns |
| Calixtlahuaca |  | step-pyramid | Pyramids on the hillside |
| Cuzco | radial | terraces, garden | Lines running out from the square; terraces above |
| Tiwanaku | grid | mound | Akapana platform and sunken courts |
| Machu | strung | terraces | Terraces on the ridge |
| Ollantaytambo | grid | terraces | Terraced fortress above the town |
| Copenhagen |  | canal, star-fort@3, gabled-row | Nyhavn, the Citadel |
| Aarhus |  | church, mole | Cathedral by the harbour |
| Kaupang | strung | mole | Viking trading place on the shore |
| Ribe | winding | church | The oldest town, its cathedral |
| Viborg |  | twin-church | Granite cathedral with two towers |
| Tunsberg |  | castle | Castle on the rock above the town |
| Attila's Court | quarters | watchtower | Timber palace with towers, as Priscus described it |
| Amsterdam | radial | canal, gabled-row, belfry | Rings of canals, gabled merchants' houses |
| Rotterdam |  | canal, stepped-skyscraper@6 | Harbour basins; modern towers |
| Utrecht |  | campanile, canal | The free-standing Dom tower; canals |
| Groningen | radial | campanile, canal | The Martini tower |
| Breda |  | church, star-fort@3 | Great church, fortress town |
| Nijmegen |  | bridge, church | Bridge over the Waal |
| Stockholm | quarters | belfry, mole | Town on islands; the tower of the town hall |
| Sigtuna | strung | church | One long street by the lake |
| Helsinki | grid | dome-church@4, star-fort@3 | White cathedral; the sea fortress |
| Birka |  | mole, mound | Viking harbour and grave mounds |
| Uppsala |  | twin-church, mound | Cathedral; the royal mounds |
| Gothenburg | grid | canal, star-fort@3 | Dutch canals and redoubts |
| Vienna | radial | church, park@4, dome-church@3 | St Stephen's, ring road and parks, Baroque dome |
| Salzburg | winding | castle, dome-church | Fortress above the cathedral |
| Graz |  | clock-tower, castle | Clock tower on the Schlossberg |
| Linz | strung | bridge, chimneys@4 | Danube bridge, steelworks |
| Klagenfurt | grid | canal, fountain | Canal to the lake; the dragon fountain |
| Bregenz |  | mole | Lakeside harbour |
| Carthage | grid | mole, rock-temple | Double harbour, the height of Byrsa |
| Utique |  | mole | Harbour town |
| Hippo Regius |  | mole, stage | Harbour and theatre |
| Gades | strung | mole | Town on a spit of land |
| Saguntum | strung | castle, stage | Fortress along the ridge, theatre below |
| Carthago Nova |  | mole, stage | Great natural harbour, Roman theatre |
| Constantinople | winding | circus, mosque@4, mole, aqueduct | Hippodrome, aqueduct, the chained harbour |
| Adrianople |  | mosque@3, bridge | The Selimiye; bridges |
| Nicaea | grid | dome-church | Grid within its walls; the council church |
| Antioch | strung | colonnade | The great colonnaded street |
| Varna | strung | mole | Harbour on the Black Sea |
| Ohrid | winding | castle, dome-church | Fortress and churches above the lake |
| Edinburgh | strung | castle, clock-tower@4 | Castle rock and the Royal Mile |
| Dublin |  | bridge, church, column@4-6 | Bridges over the Liffey; Nelson's former pillar |
| Cardiff |  | castle, clock-tower@4 | Castle and its clock tower |
| Truro |  | twin-church | Three-spired cathedral |
| Nantes |  | church, bridge | Cathedral, islands and bridges of the Loire |
| Douglas | strung | mole | Bay with its harbour |
| Addis Ababa | quarters | park | New Flower: city among eucalyptus groves |
| Harar | winding | minaret-tower, bazaar | Walled town of many mosques |
| Adwa |  | church-round | Churches on the hills |
| Lalibela |  | rock-church | Churches cut down into the rock |
| Gondar |  | castle, garden | Castles of the emperors |
| Axum |  | stelae | The stelae field |
| Palenque | quarters | step-pyramid, watchtower | Temples below the hills; the palace tower |
| Tikal | quarters | step-pyramid, step-pyramid, pond | Steep temples and reservoirs |
| Chichen Itza |  | pond, watchtower | The sacred well; the round observatory tower |
| Uxmal |  | step-pyramid | The Magician's pyramid |
| Tulum | strung | watchtower | Walled town over the sea |
| Copan |  | stelae, step-pyramid | Carved stelae in the great plaza |

## City-states

| City | Layout | Landmarks | Recalls |
|---|---|---|---|
| Brussels |  | belfry, gabled-row | Town hall and guild houses on the Grand Place |
| Bucharest | radial | arch@5, park | Arcul de Triumf |
| Florence |  | dome-church, belfry, bridge | The great dome, the Palazzo Vecchio, the old bridge |
| Kabul |  | castle, bazaar | Bala Hissar above the bazaar |
| Kathmandu | winding | pagoda, stupa | Tiered temples and the white stupa |
| Kuala Lumpur |  | twin-towers@7, mosque | The twin towers |
| Milan | radial | church, citadel | Cathedral at the centre of rings; the brick castle |
| Monaco |  | castle, mole | The rock and the harbour |
| Prague | winding | castle, bridge, clock-tower@2 | Castle, stone bridge, the clock |
| Yerevan | radial | fountain | Rose-coloured square with fountains |
| Cape Town | grid | star-fort@2 | The five-pointed castle |
| Manila | grid | star-fort@2, church | Walled Intramuros |
| Mogadishu |  | mosque, mole | Old mosques by the harbour |
| Mombasa | winding | star-fort@2 | Fort Jesus |
| Quebec City |  | star-fort@2, castle | Citadel above the river |
| Ragusa | grid | mole, campanile | Walled harbour; the bell tower on the main street |
| Rio de Janeiro | strung | aqueduct@2, mole | The Carioca aqueduct |
| Sydney |  | park, mole | Harbour and the Domain |
| Ur | winding | ziggurat, palms | The great ziggurat |
| Vancouver | grid | park, twin-towers@7 | Forest park and glass towers |
| Venice | winding | canal, campanile, gabled-row | Canals where the sea is near, and the bell tower |
| Antwerp |  | church, gabled-row | Cathedral spire and guild houses |
| Cahokia |  | mound, mound | Monks Mound and its lesser neighbours |
| Colombo |  | stupa, mole | Stupas and the harbour |
| Genoa | winding | mole, campanile | The old harbour |
| Hong Kong | strung | twin-towers@6, clock-tower@4 | Towers along the shore; the railway clock tower |
| Singapore | grid | twin-towers@7, gate-tower | Harbour city; Hindu temple tower |
| Tyre |  | mole, circus | The mole and the great hippodrome |
| Zanzibar | winding | palms, mole | Stone Town by the harbour |
| Zurich |  | twin-church, bridge | Twin towers of the Grossmuenster |
| Almaty | grid | park, tv-tower@6 | Green grid; the tower on Kok-Tobe |
| Belgrade |  | castle, dome-church@5 | Kalemegdan; Saint Sava's dome |
| Budapest | quarters | castle, bridge, dome-church@4 | Castle hill, bridges, the domes |
| Hanoi | winding | pond, pagoda | Lakes and the pagoda |
| M'Banza-Kongo | quarters | park | Royal town under its sacred trees |
| Sidon |  | mole | Phoenician harbour, sea castle |
| Valletta | grid | star-fort, dome-church | Bastions and domes on a grid |
| Bratislava |  | castle, bridge | Square castle over the Danube |
| Geneva |  | church, fountain | Cathedral and the fountain in the lake |
| Jerusalem | quarters | dome-shrine | Old city in four quarters; the golden dome |
| La Venta | strung | mound | Olmec earth pyramid |
| Lhasa |  | stupa, terraces | White stupas below the palace hill |
| Vatican City | radial | dome-church, colonnade, obelisk | The great dome, colonnades and obelisk |
| Wittenberg |  | twin-church | Two towers of the town church |

## Left to chance

Among the first four of each nation, these have only the general variation, because I know nothing distinctive about them for certain: Akkad (Babylon), Osininka (Iroquois), Grand River (Iroquois), Akwesasme (Iroquois), Muang Saluang (Siam), Taghaza (Songhai), Hsia (Mongolia).
