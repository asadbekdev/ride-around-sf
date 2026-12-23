/** The invented shop names, for every front whose real name is not known (the real ones come with shops.bin, see real() in plan.ts); `node src/features/shops/bake/check.mjs` compares them with the real ones in OpenStreetMap.
 *  "## trade[:room]" starts a list, then one shop a line:  hoods|lettering|name|tag line|native script|what the native or foreign name means
 *  hoods: * anywhere, C Chinatown, K Chinese shops of the Richmond and Sunset, M Mission and 24th, V Valencia, S Castro, N North Beach, H Haight, Y Hayes Valley, I Inner Sunset, R Clement and Geary, J Japantown, F downtown and SoMa, W the Wharf, U Union, Chestnut, Fillmore, T Tenderloin and Polk, L the Tenderloin, 6th Street and mid-Market
 *  lettering: g gold leaf, p painted script, c channel letters, n neon, v vinyl, d deco, w wood type, y psychedelic, h brush, m rotulo, b slab */
export const NAMES = `
## cafe
*|p|Gone by Noon Coffee|The fog, not the coffee
*|h|Second Wind Café|For the uphill half of the day
*|v|Slow Drip|Worth it. Sit down.
*|g|The Patient Kettle|Tea, toast and no hurry
*|p|Reluctant Mornings|Espresso, sympathy, refills
*|v|Low Tide Coffee|Roasted two blocks from here
*|h|Crumb & Kettle|Scones while they last
*|b|Layer Up Coffee|It will be cold by four
*|v|Uphill Both Ways|Espresso for the climb
*|d|The Early Ferry|Coffee and ham rolls from 5.30
*|h|Two Sugars|We remember how you take it
*|v|Cold July|Hot coffee all summer
*|p|Half Past Fog|Breakfast until it burns off
*|h|The Wobbly Table|Folded napkins free of charge
*|v|Grid & Grind|Beans by the pound
*|p|Porch Light Coffee|Come as you are
*|m|Big Mug Little Mug|You choose, we pour
*|c|Corner Pocket Coffee|One room, nine stools
*|v|Four Flights Coffee|And no elevator
*|b|Steep Street Tea|Leaves from the hills, on a hill
*|p|Aunt Fern's|Pie before noon is allowed
V|v|Loose Thread Coffee|Strong opinions, light roast
V|h|Oat & Order|Yes, we have the other milk too
V|v|Bike Lane Coffee|Park it where we can see it
V|b|Spare Key Café|Leave one, borrow a book
M|m|Café Buenos Vecinos|Good neighbors, good coffee||Good Neighbors Café
M|p|Café Sin Prisa|Aquí no corre nadie||Café Without Hurry: nobody runs here
M|m|La Taza Azul|Café de olla y pan dulce||The Blue Cup: pot coffee and sweet bread
N|g|Caffè Perditempo|Wasting time since breakfast||The Time-Waster's Café
N|p|Caffè Due Sedie|Two chairs and a third for grandpa||Two Chairs Café
N|g|Caffè della Nebbia|Espresso, amaro, arguments||Café of the Fog
N|d|Caffè Mezza Voce|Speak softly, steam loudly||Café in a Low Voice
N|p|Caffè Zio Beppe|My uncle, his machine||Uncle Beppe's Café
S|p|Chosen Family Café|There is always a chair
S|n|Extra Foam|We do the most
S|v|Good Morning Gorgeous|Coffee, eggs, compliments
H|y|Long Strange Sip|Coffee, chai and a sofa
H|y|Purple Kettle|Tea for the people
H|h|Mellow Yolk Café|Eggs all day, man
Y|v|Oat|Coffee, porridge
Y|v|Pause.|Filter, espresso, silence
Y|v|North Window|Coffee in good light
I|h|Sunset-ish Café|Close enough to the ocean
I|v|Ninth & Fog|Hot drinks near the park
I|p|Raincoat Coffee|Hang it by the door
I|v|Terrarium Tea|Leaves of every kind
R|h|Inner Outer Coffee|Which Richmond? This one.
R|p|Jam in Your Tea|Black tea, honey cake, chess
F|c|Nine to Fiveish|Coffee for the elevator
F|v|Revolving Door Coffee|In, espresso, out
F|v|Standing Meeting|No chairs. Great coffee.
F|c|Cable & Bean|Fast cups for slow mornings
W|b|Foghorn Coffee|You will hear us before you see us
W|h|The Salty Muffin|Baked by people in sweaters
U|g|Miss Pettibone's|Tea at three, gossip at four
U|p|Stroller & Bean|Room for wheels
U|v|Lawn Chair Coffee|Take it to the park
T|n|Night Shift Coffee|Open when you are
T|b|Second Shot|Everybody gets one
J|v|Nekojita|Tea that has cooled down|ねこ舌|Cat's Tongue: said of people who cannot drink hot tea
C|b|Old Friends Tea Room|Since the last pot|老友茶室|Old Friends Tea Room
C|b|Cloud & Mist Tea|Tea leaves by the ounce|雲霧茶莊|Cloud and Mist Tea Company
C|c|One Good Pot|Tea, buns, newspapers|一壺好茶|One Pot of Good Tea
CK|c|Pearl Street Milk Tea|Extra pearls, no judgment|珍珠街奶茶|Pearl Street Milk Tea
K|c|Streetcar Tea House|Off at our stop|電車茶座|Streetcar Tea House
K|c|Sea Fog Café|Milk tea, toast, macaroni soup|海霧茶餐廳|Sea Fog Tea Restaurant
L|c|Aden Lantern Coffee|Spiced coffee, honey cake, late hours||A lantern from Aden, the port in Yemen
L|b|Refill Twice Coffee|A dollar less if you bring the cup
L|v|Slow Bus Coffee|You have time for one
L|c|Cà Phê Hẻm Nhỏ|Cà phê sữa đá • Sinh tố||Little Alley Coffee: iced milk coffee, fruit shakes
## restaurant
*|p|Soup Weather|Which is every day
*|b|The Leaning Fork|Honest plates on a steep block
*|h|Seconds, Please|Nobody leaves hungry
*|v|Kitchen on the Slope|Supper with a tilt
*|g|Blue Door Supper Room|Ring twice, bring friends
*|p|Marguerite's Porch|Sunday chicken every day
*|m|Big Pickle Sandwiches|Stacked with love and vinegar
*|b|Sourdough & Co-Pilots|Sandwiches for two
*|w|The Climbing Goat|Grill. Goat cheese, no goats.
*|c|Curry Up Hill|Tandoor and takeaway
*|p|Turmeric & Tea|Home cooking from Kochi
*|m|Saffron Staircase|Biryani by the bucket
*|v|Lemongrass Letter|Thai lunches, long noodles
*|c|Mango Umbrella Thai|Sticky rice for sunny hours
*|h|Injera & Friends|Eat with your hands
*|p|Olive or Twist|Greek plates, loud cousins
*|b|Hot Plate Social|Pancakes, news, more pancakes
*|n|Late Supper Club|Kitchen open till one
*|v|Rice Is Nice|Bowls, broth, pickles
*|h|Tofu Good to Be True|Plants, generously
*|c|Seoul Cousins|Barbecue for two or ten
*|c|Falafel Compass|Every good road leads here
*|p|The Borrowed Spoon|Recipes from the neighbors
*|w|Ember & Oak|Wood fire, warm bread
*|v|Small Hours Kitchen|Dinner after the show
V|v|Table Manners|Optional
V|h|The Third Taco|You were always going to
V|v|Common Radish|Vegetables with ambition
V|b|Pie Hole in the Wall|Slices till late
V|d|Velvet Artichoke|Dinner and records
M|m|Taquería La Neblina|Tacos • Burritos • Tortas||The Fog Taqueria
M|m|Taquería Dos Volcanes|Salsa de dos fuegos||Two Volcanoes Taqueria: salsa of two fires
M|m|El Burro Contento|Burritos que hacen sonreír||The Happy Donkey: burritos that make you smile
M|p|Antojitos La Comadre|Hecho en casa, contado en la calle||The Comadre's Snacks: made at home, told in the street
M|m|El Pulpo Feliz|Mariscos frescos||The Happy Octopus: fresh seafood
M|h|Tamales La Madrugada|Calientitos desde las cinco||Small Hours Tamales: nice and hot from five o'clock
M|m|Mi Abuelita Manda|Cocina casera||My Granny Is in Charge: home cooking
M|n|El Último Taco|Abierto hasta tarde||The Last Taco: open till late
M|m|El Gallo Dormido|Pollos a la brasa||The Sleeping Rooster: chicken over coals
M|b|Birriería El Compa|Consomé los domingos||The Buddy's Birria House: broth on Sundays
M|p|La Cuchara de Palo|Sopas y guisados||The Wooden Spoon: soups and stews
M|m|Taquería Sube y Baja|Para la cuesta||Up and Down Taqueria: for the hill
M|p|Comal y Canela|Maíz, chile, chocolate||Griddle and Cinnamon: corn, chile, chocolate
M|m|Pupusas La Prima|Revueltas, queso, loroco||The Cousin's Pupusas: mixed, cheese, loroco
N|p|Osteria del Gatto|The cat approves the fish||The Cat's Tavern
N|g|Trattoria La Salita|Pasta at the top of the climb||The Climb Trattoria
N|g|Osteria Piano Piano|Slowly, slowly, then dessert||Slowly Slowly Tavern
N|m|Pizzeria Quattro Angoli|Four corners, one oven||Four Corners Pizzeria
N|p|Gnocchi Giovedì|Every day is Thursday||Thursday Gnocchi
N|g|Trattoria Basta Così|You will say it. We will not listen.||That's Enough Trattoria
N|p|Vino e Vicini|Wine and neighbors||Wine and Neighbors
N|b|Nonna's Second Kitchen|The first one is full
N|d|Ristorante Bella Nebbia|Cioppino on Fridays||Beautiful Fog Restaurant
S|n|Good Judy's Diner|Eggs over everything
S|p|Brunch With the Girls|All of them
S|c|The Hungry Bear|Large portions, soft lighting
S|v|Plus One|Dinner, no explanations
H|y|Cosmic Ladle|Lentils, love, hot sauce
H|y|Magic Carpet Falafel|You have arrived
H|h|Slice of Peace|Pizza for everyone
H|y|Sunflower Skillet|Breakfast at any hour
Y|v|Kindling|Wood fire, winter greens
Y|v|The Second Fork|Shared plates
Y|v|Salt Room|Fish, plainly
Y|v|Intermission|Supper before the overture
I|v|Dumpling Weather|Fog rolls in, dumplings roll out
I|c|Umbrella Ramen|Broth for gray days
I|h|Fern Street Soup|Park food for park people
I|c|N Is for Noodle|Next stop, lunch
R|b|Borscht & Found|Pelmeni, pickles, grandmothers
R|c|Rangoon Lane Kitchen|Tea leaf salad and stories
R|p|Clement Weather|Soup inside, fog outside
R|c|Banh Mi Oh My|Crackle guaranteed
F|c|Desk Lunch Deli|Napkins included
F|g|The Second Mortgage|Steaks and chops
F|v|Bowl & Briefcase|Salads for serious people
F|d|The Closing Bell|Oysters, martinis, sighs
F|c|Fifteen Minute Noodles|We timed it
W|b|The Crabby Captain|Chowder in a bread bowl
W|h|Net Results Fish House|Caught, cooked, served
W|m|Holy Mackerel Grill|Fish and chips, gulls not included
W|p|Bread Bowl Betty's|Hot chowder, warm welcome
U|v|Fig & Fennel Hall|Garden plates, good wine
U|p|Perfectly Good Pasta|Better than that, really
U|g|The Marina Goose|Roast bird, window seats
U|v|Leash & Linger|Patio lunches, water bowls
T|c|Phở Sớm|Noodle soup from seven||Early Phở
T|n|Lucky Ladle|Open late, open heart
T|p|Kebab Karavan|Charcoal and mint
J|v|Kiri no Soba|Buckwheat noodles in the fog|霧のそば|Soba of the Fog
J|b|Mikazuki Ramen|Under a crescent moon|三日月らーめん|Crescent Moon Ramen
J|p|Hinode Shokudo|Set lunches, extra rice|日の出食堂|Sunrise Diner
J|v|Little Lid Donburi|Lift and enjoy|ふたの丼|Bowls with a Lid
C|b|Golden Fog Restaurant|Banquets upstairs|金霧酒家|Golden Fog Restaurant
C|b|Eight Blessings Noodles|Pulled, cut, slurped|八福麵館|Eight Blessings Noodle House
C|c|Moon Rabbit Dim Sum|Carts until they are empty|月兔點心|Moon Rabbit Dim Sum
CK|c|Good Luck Roast Meats|Duck • Pork • Soy chicken|好運燒臘|Good Luck Roast Meats
CK|c|Po Po's Dumplings|Folded by hand, by grandma|婆婆餃子|Grandma's Dumplings
C|b|Nine Bends Noodles|As crooked as the best street|九曲麵家|Nine Bends Noodle House
CK|c|Bao Bao Congee|Rice porridge from six|飽飽粥麵|Good and Full Congee and Noodles
C|b|Hill City Kitchen|Home dishes, steep prices no|山城小廚|Hill City Kitchen
CK|n|Fog Town Hot Pot|Bring a cold friend|霧都火鍋|Fog Capital Hot Pot
C|p|Spring Breeze Vegetarian|Buddha's delight daily|春風素食|Spring Breeze Vegetarian
C|b|Bright Moon Pavilion|Weddings, birthdays, Tuesdays|明月樓|Bright Moon Pavilion
CK|c|Leaping Fish Seafood|From tank to table|魚躍海鮮酒家|Leaping Fish Seafood Restaurant
C|n|Red Lantern Sichuan|Mild is a kind of spicy|紅燈籠川菜|Red Lantern Sichuan
CK|c|Sunday Dim Sum|Seven days a week|星期日點心|Sunday Dim Sum
C|c|Big Bowl Restaurant|Really very big|大碗飯店|Big Bowl Restaurant
K|c|Fat Goose Roast Meats|Crisp skin, ready at eleven|肥鵝燒臘|Fat Goose Roast Meats
K|c|North Wind Dumplings|Boiled, fried, frozen|北風餃子|North Wind Dumplings
K|c|Little Fish Ball Shop|Curry or plain|魚蛋小店|Little Fish Ball Shop
K|p|Auntie's Kitchen|Eat more, you are thin|阿姨廚房|Auntie's Kitchen
K|c|Seaside Noodle House|Five blocks from the beach|海邊麵館|Seaside Noodle House
K|c|No. 22 Dumpling House|Take a number. Any number.|二十二號餃子館|Number 22 Dumpling House
K|c|Sweet Sweet Dessert|Mango, sago, red bean|甜甜糖水|Sweet Sweet Dessert Soups
L|c|Phở Sương Mù|Phở bò • Phở gà • Chả giò||Fog Phở: beef, chicken, fried rolls
L|c|Bánh Mì Hai Chị Em|Bánh mì • Cà phê sữa đá||Two Sisters Bánh Mì
L|b|Cơm Tấm Ngõ Nhỏ|Cơm tấm • Bún • Nước mía||Little Lane Broken Rice: noodles, sugar cane juice
L|c|Quán Đèn Dầu|Bún bò • Lẩu • Cơm||The Oil Lamp: beef noodle soup, hot pot, rice
L|c|Bếp Bà Nội|Món ăn gia đình||Grandmother's Kitchen: family dishes
L|c|Hadramaut Table|Lamb haneeth, rice, sweet tea||From Hadramaut, a valley in Yemen
L|b|Saba Oven|Yemeni bread, saltah, honey||Saba: the old kingdom of Sheba
L|c|Tea With Cardamom|Yemeni kitchen, open late
L|m|Lonchería El Gallo Madrugador|Desayunos todo el día||The Early Rooster: breakfast all day
L|m|Tortas La Buena Esquina|Tortas • Jugos • Licuados||The Good Corner: sandwiches, juices, shakes
L|m|El Comal de Lupe|Tacos • Sopes • Pozole||Lupe's Griddle
L|c|Tandoor at Midnight|Karahi • Naan • Chai
L|c|Lahore Umbrella|Biryani, nihari, hot naan
L|b|Mustard Seed Curry House|South Indian lunches, dosas
L|p|Chai & Paratha Corner|Eat standing, stay talking
L|m|Turo-Turo sa Kanto|Adobo • Sinigang • Pancit||Point and Choose on the Corner: a Filipino lunch counter
L|n|Double Shift Diner|Breakfast at any hour
L|c|Basil After Dark|Thai noodles until two
## bar
*|n|The Last Transfer|One for the bus
*|n|Tilted Glass|Level bar, steep street
*|d|The Overcoat|Whiskey and radiators
*|w|The Drowsy Sea Lion|Est. a while ago
*|n|Lucky Pigeon|Darts, jukebox, no TV
*|n|Fog Cutter Lounge|Rum, lime, low light
*|w|Saint Nobody's|Patron of the back booth
*|n|The Neon Artichoke|Cocktails and small fries
*|d|Parlor Trick|Watch the ice
*|n|One More Hill|You have earned it
*|w|The Loose Cable|Beer for grip men and women
*|n|Handrail|Hold on to something
V|n|Elbow Patch|Books behind the bar
V|n|The Slow Zipper|Natural wine, vinyl nights
V|d|Dial Tone|Payphone still works
M|n|La Última y Nos Vamos|Cantina||One Last Round and We're Off
M|n|La Rana Verde|Cerveza bien fría||The Green Frog: ice-cold beer
M|n|Bar Media Luna|Boleros los jueves||Half Moon Bar: boleros on Thursdays
S|n|The Second Husband|Better than the first
S|n|The Understudy|Showtunes on Mondays
S|n|Glitter Pending|Dance floor in back
S|n|Tall Dark & Handrail|Strong pours
N|n|The Beatnik's Overcoat|Jazz in the basement
N|d|Telegraph & Tonic|Gin with a view of gin
N|n|The Unpublished Poet|Readings, rejections, rye
N|n|Bar Aspetta|Wait here a moment||Wait Bar
H|n|The Velvet Toad|Loud on weekends
H|n|Lava Lounge Lizard|Slow lamps, slow drinks
H|y|Feedback Loop|Live and too loud
Y|n|Stay for the Bows|Open after the opera
Y|v|Low Bar|We clear it
I|n|The Damp Raincoat|Stout, stew, a fireplace
R|n|Foghorn Leg Room|Booths for tall people
R|w|The Wet Shamrock|Trad music Sundays
R|n|Avenue Eleven|Beer, shuffleboard, neighbors
F|d|The Expense Account|Somebody else is paying
F|n|Elevator Pitch|Going down
F|d|The Brass Teller|Cocktails in a small vault
W|w|The Barking Dock|Grog and pretzels
W|n|Anchor & Awful|Terrible jokes, fine rum
U|g|The Polished Oar|Wine, sweaters, sailing talk
U|n|Cowlick|Beer garden in back
T|n|The Midnight Mayor|Vote early, drink late
T|n|Room Service|Cocktails, no rooms
T|n|Hush Money|Knock, then smile
J|n|Amayadori|Whisky until it stops raining|雨宿り|Shelter from the Rain
C|n|Jade Tiger Bar|Mai tais, dice cups, darts|玉虎酒吧|Jade Tiger Bar
C|n|Paper Dragon Lounge|Karaoke nightly|紙龍酒廊|Paper Dragon Lounge
L|n|The Dented Halo|Cheap beer, good jukebox
L|n|Last Good Stool|Open at noon
L|d|The Understudy|Cocktails before and after the show
## grocery
*|m|Corner Store Numero Uno|There is no number two
*|b|Good Apple Grocery|We ate the bad ones
*|m|Pantry Raid Market|Open till midnight
*|c|Ladder Street Market|Produce • Deli • Cold drinks
*|b|Hilltop Provisions|Everything but a parking spot
*|m|Mr. Turnip's|Greens, beans, good gossip
*|p|Plum Easy Market|Fruit, bread, flowers
*|c|Milk & Matches|The essentials
*|b|Peck & Bushel|Farm crates in the city
*|c|Sunny Corner Market|Sandwiches made to order
*|h|The Reasonable Radish|Organic, within reason
*|m|Cheddar Late Than Never|Cheese, wine, crackers
*|b|Brine & Barrel|Olives, pickles, tinned fish
V|v|Rind Your Own Business|Cheese by the quarter pound
V|b|Bushel of Reasons|Bulk bins, bring a jar
M|m|Mercado La Buena Suerte|Frutas • Verduras • Carnes||Good Luck Market: fruit, vegetables, meat
M|m|Frutería El Mango Feliz|Fruta fresca todo el año||The Happy Mango Fruit Shop: fresh fruit all year
M|m|Carnicería Los Primos|Carne asada los sábados||The Cousins' Butcher Shop: grilled beef on Saturdays
M|m|Abarrotes Doña Luz|De todo un poco||Doña Luz's Groceries: a bit of everything
M|p|Mercadito El Colibrí|Chiquito pero picoso||The Hummingbird Little Market: small but spicy
M|m|Las Tres Naranjas|Jugos y licuados||The Three Oranges: juices and shakes
N|g|Salumeria Buon Vicino|Prosciutto, pecorino, opinions||Good Neighbor Deli
N|p|Alimentari Zia Carla|Oil, anchovies, dry pasta||Aunt Carla's Grocery
S|p|Peaches & Dreams|Fruit, cheese, bubbles
H|y|Paisley Pantry|Bulk rice for the revolution
H|h|Far Out Foods|But close to home
Y|v|Larder|Bread, butter, wine
I|h|Fogbelt Farm Stand|Artichokes most of the year
I|m|Beet Street Produce|Drop in
R|b|Smoked & Pickled|Herring, rye, honey cake
R|m|Avenue Fruit Basket|Persimmons in November
F|c|Lobby Market|Snacks for the 40th floor
F|v|The Quick Fig|Lunch to go
W|b|Dockside Dry Goods|Water, sunscreen, sweatshirts
U|g|Pemberton's Provisions|Picnics packed while you wait
T|c|Two Doors Market|Hot coffee, cold soda
J|c|Asagohan Market|Rice, miso, pickles|朝ごはん市場|Breakfast Market
CK|c|Good Harvest Produce|Fresh from the Delta daily|豐收菜市場|Good Harvest Produce Market
C|c|Great Fortune Dried Seafood|Scallops • Abalone • Mushrooms|鴻福海味|Great Fortune Dried Seafood
C|b|Gold Mountain Grocery|Rice by the sack|金山雜貨|Gold Mountain Grocery
CK|c|Little Bok Choy Market|Greens stacked at dawn|小白菜市場|Little Bok Choy Market
C|c|East Wind Meats|Butcher and barbecue|東風肉食公司|East Wind Meat Company
CK|c|Big Orange Fruit Market|Oranges, pomelos, longans|大橙果欄|Big Orange Fruit Market
CK|c|Fresh Every Day|Vegetables, tofu, live crab|日日鮮市場|Fresh Every Day Market
K|c|Fruit Uncle|He picks, you peel|水果阿伯|Fruit Uncle
K|c|Twin Fish Market|Fish, clams, geoduck|雙魚海鮮市場|Twin Fish Seafood Market
L|c|Uncle Saleh's Corner|Milk, bread, phone cards, news
L|b|Four Lamps Market|Open until the last bus
L|c|Two Doors Down Grocery|Rice, beans, batteries
L|c|Big Heart Food Mart|Cold drinks, warm welcome
L|v|Eggs Butter & Else|A small shop for everything
L|c|Sunny Side Liquor & Deli|Sandwiches made to order
L|c|Chợ Nhỏ Góc Phố|Rau tươi • Gạo • Nước mắm||Little Market on the Corner: greens, rice, fish sauce
## clothes
*|p|Sweater Weather|Knitwear for July
*|v|The Fifth Pocket|Denim, mended and new
*|g|Buttons & Bygones|Vintage, lightly loved
*|h|Second Sleeve|Secondhand, first rate
*|v|Windbreak Outfitters|Dress for four seasons a day
*|b|Resoled & Reborn|Boots good for another hill
*|m|Hat's Entertainment|Caps, cloches, fedoras
*|p|Little Mittens|Clothes for small people
*|v|Layer Cake|Shirts, sweaters, coats, repeat
V|v|Selvedge & Sons|Raw denim, patient owners
V|h|Moth Proof Vintage|Mostly
V|v|Pocket Square Mile|Shirts cut in the Mission
M|m|Zapatería Paso a Paso|Zapatos y botas||Step by Step Shoes: shoes and boots
M|p|Vals de Abril|Vestidos de quinceañera||April Waltz: quinceañera dresses
M|m|Botas El Camino Largo|Piel de verdad||The Long Road Boots: real leather
M|p|Ropa La Mariposa|Para toda la familia||The Butterfly Clothing: for the whole family
N|g|Sarto & Figlia|Suits by a father and his daughter||Tailor and Daughter
S|n|Sequins & Socks|For day and for night
S|v|The Rainbow Button|Shirts with room to dance
S|p|Big Wig Supply|Hair today
H|y|Electric Marmalade|Velvet, fringe, sunshine
H|y|Tangerine Attic|Vintage from five decades
H|y|Cosmic Sock Drawer|Lost ones find each other
H|m|Tie-Dye For|Shirts dipped out back
H|y|Granny's Wild Closet|She was there
H|h|Daydream Denim|Patched, flared, faded
Y|v|Hem|Clothing
Y|v|Linen Dept.|Undyed things
Y|v|Plain Goods|Workwear, quietly
Y|v|Thistle & Thread|Made to measure
I|p|The Cardigan Shop|You forgot yours, didn't you
R|v|Warm Coats & Warmer Coats|Two racks
F|v|Collar & Cable|Shirts pressed by five
F|g|Whitlock Tailors|Alterations while you wait
W|m|Told You It Was Cold|Sweatshirts from ten dollars
U|v|Seersucker Punch|Weekend dresses
U|p|Pearl & Pinstripe|For weddings and waterfront
U|g|Madame Trousseau|Linens and lace
T|n|Platform Theory|Tall shoes, taller stories
J|v|Indigo Post|Aizome shirts and scarves|藍染屋|Indigo Dye Shop
C|b|Red Thread Tailors|Cheongsam cut to measure|紅線裁縫|Red Thread Tailors
C|g|House of Silk|Brocade by the yard|絲綢之家|House of Silk
C|c|Embroidered Slipper|Shoes, slippers, jackets|繡花鞋店|Embroidered Shoe Store
L|b|Warm Coat Thrift|Everything under twenty
L|h|Second Act Thrift|Costumes, coats, boots
L|c|Hem & Zipper|Alterations while you wait
## beauty
*|m|Slightly Off the Top|Walk-ins welcome
*|p|Roots & Regrets|Color, curls, comfort
*|b|Mane Street Barbers|Hot towels, warm radio
*|v|The Good Side|We will find it
*|p|Bang Theory|Fringe science
*|c|Nail It Down|Manicures and pedicures
*|b|Cut & Dry Barber Co.|Fades, trims, silence on request
*|v|Hair of the Fog|Humidity specialists
*|p|Polished & Punctual|Nails by appointment
*|m|Short Back & Sideburns|Barbers to the block
*|v|Ten Little Toes|Pedicures with a view
*|h|Beard Necessities|Shaves and shines
V|v|Split Ends Meet|Cuts on a sliding scale
M|m|Salón Bella Esquina|Cortes y color||Beautiful Corner Salon: cuts and color
M|m|Barbería Los Tocayos|Dos barberos, un nombre||The Namesakes' Barber Shop: two barbers, one name
M|p|Uñas Arcoíris|Manicure y pedicure||Rainbow Nails
M|b|El Buen Corte|Peluquería||The Good Cut: hairdresser
N|g|Barbiere Figaretto|Shaves with an aria||Little Figaro the Barber
S|n|Marquee Barbers|Now showing: you
S|p|Buff & Polish|Nails, brows, pep talks
S|v|Werk Room|Cuts, lashes, courage
H|y|Kaleidoscope Cuts|Color, more color
H|y|Halo Goodbye Hair|Peace, love, conditioner
Y|v|Part|Hair, left or right
Y|v|Clay & Cloud|Facials
I|p|Parkside Perms|Set and gossip
R|m|Six Chairs Barber|Five barbers, one nap
F|c|Lunch Break Blowout|Back by one
F|b|Boardroom Barbers|Close shaves only
U|p|Lather, Linger|Blowouts and bubbles
U|v|Brow & Arrow|Straight to the point
T|c|Two Mirrors|Cuts till ten
J|v|Tsubaki Hair|Camellia oil and quiet|椿ヘア|Camellia Hair
CK|c|Peony Beauty|Hair • Facial • Perm|牡丹美容|Peony Beauty
CK|c|Quick Cut Barber|Ten minutes, ten dollars|快剪理髮|Quick Cut Barber
C|c|Happy Feet Massage|Sit down, shoes off|足樂足部按摩|Foot Joy Foot Massage
CK|c|New Look Hair Salon|Perms since forever|新貌髮廊|New Look Hair Salon
L|b|Good Chair Barbers|Haircuts, shaves, news
L|c|Fade Into Fog Barber|Walk in, walk out sharper
L|c|Number Two on the Sides|Barber shop, two chairs
L|c|Tiệm Tóc Bông Sen|Cắt • Uốn • Nhuộm||Lotus Hair Salon: cut, perm, color
## laundry
*|m|Spin City Slickers|Wash • Dry • Fold
*|c|Lost Sock Laundry|Found ones on the wall
*|c|Bubble & Squeak Wash|Big machines, clean floors
*|b|Tumble & Fold|Drop off by nine
*|c|Suds Uphill|Wash and fold
*|m|The Clean Getaway|Coin laundry, open late
*|c|Quarters Please|Coin laundry
*|c|Sunday Best Cleaners|Pressed by hand
*|p|Presto Presso Cleaners|In by ten, out by five
*|v|Suds & Cliffhangers|Drama in every load
*|c|Warm Cycle|Open six to eleven
V|c|Delicate Subjects|Dry cleaning, discreetly
M|m|Lavandería Burbujas|Lave • Seque • Doble||Bubbles Laundry: wash, dry, fold
M|m|Lavandería Sol y Agua|Abierto todos los días||Sun and Water Laundry: open every day
N|c|Panni Puliti|Shirts with sharp corners||Clean Clothes
S|c|Dirty Laundry Confidential|We have heard everything
H|y|Good Karma Laundromat|Comes back around, clean
U|g|Starch & Order|Shirts, gowns, linens
T|c|All Night Wash|The dryers are warm
CK|c|White Cloud Laundry|Shirts folded, buttons found|白雲洗衣|White Cloud Laundry
C|c|Fresh & Clean Laundry|Same day service|清新洗衣店|Fresh and Clean Laundry
L|b|Odd Sock Laundromat|Forty washers, one lost sock
L|c|Warm Quarters Laundry|Coin wash, folding tables
L|c|Third Rinse Coin Wash|Last wash at nine
## bakery
*|p|Up Before You|Bread at dawn
*|b|Upper Crust Up Top|Sourdough on the hill
*|h|Flour Hour|Loaves, buns, crumbs
*|p|The Early Loaf|Baked here at four
*|p|Whisk Averse|Cakes without fear
*|m|Dough Re Mi|Donuts in three sizes
*|h|Batter Than Nothing|Cakes for no reason
*|p|Butter Late|Croissants till they run out
V|v|Proof of Life|Starter older than us
M|m|Panadería Pan Nuestro|Conchas, cuernos, orejas||Our Bread Bakery: shells, horns, ears (sweet breads)
M|p|La Espiga Contenta|Pan caliente a las seis||The Happy Ear of Wheat: hot bread at six
M|m|Pan de Mañana|El de hoy también está bueno||Tomorrow's Bread, also Morning Bread: today's is good too
N|p|Biscotti & Gossip|Both twice baked
N|g|Pasticceria Zuccherino|Cannoli filled to order||Little Sugar Pastry Shop
S|p|Proud Crumb|Cakes with a message
H|y|Flower Flour|Banana bread for peace
Y|v|Loaf|Bread
I|h|Crumb Bench|Buns for the park
R|p|Honey Cake Hill|Medovik by the slice
F|c|Bagels & Deadlines|Toasted before nine
W|b|The Sourdough Gull|Guard your loaf
U|p|Petite Miette|Tarts in tiny boxes||Little Crumb
J|v|Dango Before Flowers|Mochi, dango, red bean|花より団子|Dumplings over Flowers (a proverb)
C|b|Good Word Fortune Cookies|Fortunes that mean well|吉言餅家|Good Word Bakery
CK|c|Mr. Egg Tart|Warm at ten and two|蛋撻先生|Mr. Egg Tart
CK|c|Sweet Coconut Bakery|Cocktail buns, coffee|椰香餅家|Coconut Fragrance Bakery
C|c|Full Moon Bakery|Mooncakes in every season|滿月餅店|Full Moon Bakery
L|c|Five A.M. Donuts|Hot at five, gone by nine
L|h|Day-Old & Lovely|Bread at half price
## bank:office
*|c|Golden Hills Savings|Slow and steady up
*|g|Pacific Penny Bank|Small change welcome
*|c|Bridge & Bay Credit Union|Owned by its neighbors
*|c|First Fog Trust|Clear by noon
*|v|Piggy & Partners|Savings without tears
*|c|Seventh Hill Credit Union|Low rates, high ground
F|g|Montgomery Mutual Trust|A handshake and a vault
F|c|Harbor Ledger Bank|Since the tide came in
F|c|Clipper Commercial|Business banking
M|c|Unión de Crédito Vecinos|Tu dinero, tu barrio||Neighbors Credit Union: your money, your neighborhood
N|g|Banca della Collina|Letters of credit and lollipops||Bank of the Hill
C|g|Gold Mountain Savings|Red envelopes at New Year|金山儲蓄銀行|Gold Mountain Savings Bank
CK|c|Evergreen Pine Bank|Long life to your savings|松青銀行|Evergreen Pine Bank
## books
*|g|The Second Draft|Books, slightly revised
*|p|Unfinished Novel|New, used, abandoned
*|w|Foxed & Bound|Old paper, fair prices
*|h|The Margin Note|Annotated copies cost extra
*|b|Rainy Day Reader|Stay as long as it lasts
*|g|Overdue|Not a library
V|v|Plot Holes|Mysteries and gardening
M|p|Librería Página Suelta|Libros nuevos y usados||Loose Page Bookstore: new and used books
N|g|The Unpaid Poet|Chapbooks and cheap books
S|p|Between the Covers Bookshop|Romance, history, both
H|y|Turn the Page, Man|Paperbacks and posters
Y|v|Colophon|Art books
I|p|Raincoat Books|Read here till it clears
R|h|Shelf Life|Stacked to the ceiling
J|v|Machi no Honya|Manga, magazines, maps|まちの本屋|The Neighborhood Bookshop
C|b|Scent of Ink Books|Books, brushes, newspapers|墨香書店|Scent of Ink Bookstore
L|w|Stairwell Books|Paperbacks for a dollar
## pharmacy
*|c|Feel Better Pharmacy|Prescriptions and popsicles
*|g|Hillside Apothecary|Remedies and good advice
*|c|Chin Up Drugs|Open till ten
*|b|Spoonful Pharmacy|Sugar on request
M|c|Farmacia Buen Remedio|Recetas y consejos||Good Remedy Pharmacy: prescriptions and advice
S|c|Heart & Sleeve Pharmacy|We know your name
F|c|Take Two Drugstore|Call us in the morning
C|c|Kind Heart Pharmacy|Western and Chinese medicine|仁心藥房|Kind Heart Pharmacy
L|c|Around the Corner Pharmacy|Prescriptions, bus passes
## hotel
*|n|Hotel Pigeon Post|Rooms by the day or week
*|n|The Upper Landing|Forty rooms, one elevator
*|d|Hotel Lamplight|A light in every window
*|g|The Bay Window Hotel|Every room has one
*|n|Hotel Halfway Up|Halfway to the top
F|d|The Copper Lantern|Doorman, lobby, piano
F|g|Hotel Meridian Hill|Rooms with a slope
F|n|Hotel Nightcap|Bar downstairs
T|n|Hotel Alder Arms|Transients welcome
W|b|The Sleepy Pelican Inn|Wake to sea lions
M|n|Hotel Buenas Noches|Cuartos limpios||Hotel Good Night: clean rooms
N|n|Albergo Tre Gradini|Three steps up||Three Steps Inn
C|n|Moon Gate Hotel|Quiet rooms|月門旅館|Moon Gate Hotel
L|n|Hotel Calico|Rooms by the week
L|n|Hotel Seabright|Tourist rooms, clean sheets
L|n|The Ambergate|Residential hotel
## bike
*|b|Spoke Too Soon|Repairs by Friday
*|v|True Wheel|Built, trued, tuned
*|h|Chain Reaction Time|Flats fixed while you wait
*|m|Granny Gear Cycles|For the last block home
*|c|Brake Even|Fair prices, good pads
V|v|Tag Along Cycles|Cargo bikes and trikes
M|m|Bicis La Bajada|De subida también||Downhill Bikes: uphill too
H|y|Handlebar Mustang|Cruisers and streamers
L|b|Spoke Too Soon Cycles|Used bikes, new brakes
## flowers
*|p|Bunch of Apologies|Bouquets in a hurry
*|h|Stem & Leaf Plot|Counted by the dozen
*|p|Eight O'Clock Bloomers|Open till then
*|v|Stem Wiser|Advice with every bunch
*|p|Forgive Me Flowers|It works
M|p|Florería Cempasúchil|Flores para vivos y muertos||Marigold Flower Shop: flowers for the living and the dead
N|p|Fiori di Ogni Giorno|Flowers for a Tuesday||Everyday Flowers
S|p|Bouquet Garni Gay|Peonies and gossip
H|y|Flowers in Your Hair|Pins included
Y|v|One Stem|Flowers
C|c|Spring Blossom Flowers|Orchids for every opening|春花花店|Spring Blossom Flower Shop
L|h|Sidewalk Carnations|Five dollars a bunch
## general
*|b|The Loose Screw Hardware|Keys cut, advice free
*|m|Odds & Ends Meet|Household things
*|p|Paper Weight|Cards, ink, envelopes
*|p|Yarn Over Yonder|Wool, needles, company
*|v|Grandma's Lightbulbs|Lamps rewired
*|b|Lock, Stock & Bagel|Keys and breakfast
*|m|Kites & Whistles|Toys for wind
*|v|Fern Whisperer|Houseplants, forgiven
*|h|Rent-a-Ukulele|Lessons by the hour
*|v|Cracked It|Phones and tablets repaired
*|b|Nuts, Bolts & Dolts|Ask us anything twice
*|p|Wrapped Attention|Gifts and very good tape
*|c|Bright Side Lamps|Lamps, shades, bulbs
*|m|Jigsaw & Son|Puzzles and board games
*|c|Paint the Town|Paint, brushes, ladders
*|h|Umbrella Hospital|Inside out is our specialty
*|v|Pen Pal Stationers|Letters are not dead
*|g|Fig. 1 Frames|Pictures framed on site
V|v|Slow Fader Records|Vinyl, needles, patience
V|v|Cactus Makes Perfect|Succulents, pots, sand
V|h|Taxi Dermist's Daughter|Curiosities and moths
V|b|Reclaimed & Renamed|Old wood, new tables
M|m|Piñatas Dale Dale|Fiestas y dulces||Hit It Hit It Piñatas: parties and sweets
M|m|El Tornillo Suelto|Ferretería y llaves||The Loose Screw: hardware and keys
M|p|Discos La Aguja|Cumbia • Salsa • Bolero||The Needle Records
M|p|Botánica Luz de Luna|Velas, hierbas, consejos||Moonlight Botánica: candles, herbs, advice
M|m|Imprenta La Paloma|Carteles y tarjetas||The Dove Print Shop: posters and cards
M|c|Envíos Hasta la Puerta|Dinero y paquetes||To the Door Shipping: money and parcels
N|g|Accordion to Whom|Accordions tuned and sold
N|p|Carta & Ceralacca|Paper and sealing wax||Paper and Sealing Wax
N|d|The Olive Press Print Shop|Posters, cards, pamphlets
S|m|Fabulous Hardware|Tools, glitter, hinges
S|p|Card Carrying Member|Cards for every occasion, some rude
H|y|Incense & Sensibility|Candles, crystals, common sense
H|y|Slow Moon Records|Used LPs, some warped
H|y|Lava Lamp Clinic|We bring back the glow
H|y|Patchouli & Sons|Oils, beads, tapestries
H|h|Sitar Heroes|Strings, drums, lessons
Y|v|Nine Objects|No more, no fewer
Y|v|Blank|Paper goods
I|h|The Curious Newt|Science toys and fossils
I|p|Fog & Fiddle|Violins rented
I|m|Dinosaur Post Office|Toys, cards, stickers
R|m|Everything & a Bucket|Housewares stacked high
R|p|Matryoshka Attic|Dolls inside dolls
F|c|Lost Umbrella Office|Umbrellas, chargers, ties
F|v|Ink About It|Pens and planners
W|m|Seas the Day Souvenirs|Magnets, mugs, spoons
W|m|I Left My Hat Here|Hats, bells, tiny cable cars
W|b|Barnacle Betty's Knots|Ropes, shells, ships in bottles
U|p|Ribbon & Rye|Gifts for hosts
U|v|Tidy Little House|Soap, linen, baskets
U|g|Merriweather Lamps|Antiques with plugs
T|c|Dollar Fifty Store|Inflation, sorry
T|c|Dial Again Phones|Unlocked and repaired
J|v|Kami to Ito|Washi, ribbon, thread|紙と糸|Paper and Thread
J|v|The Little Knife|Kitchen knives sharpened|小さな包丁|The Little Kitchen Knife
J|v|Maneki Goods|Bowls, chopsticks, lucky cats|まねき雑貨|Beckoning Sundries
C|c|One Heart Herbs|Ginseng weighed to the gram|同心藥材行|One Heart Herbal Medicine
C|b|Hundred Herbs Hall|Teas for what ails you|百草堂藥行|Hundred Herbs Hall
C|b|Cloud Dragon Arts|Vases, fans, carvings|雲龍工藝品|Cloud Dragon Arts and Crafts
C|m|House of Kites|Dragons that really fly|風箏之家|House of Kites
C|b|Four Treasures|Brush, ink, paper, inkstone|文房四寶|Four Treasures of the Study
C|c|Safe Journey Travel|Tickets, visas, buses|平安旅行社|Safe and Sound Travel Agency
C|c|Fair Wind Ginseng|Roots, teas, gift boxes|順風參茸行|Fair Wind Ginseng and Antler
C|b|Old Clock Shop|Repairs while you walk around|老鐘錶行|Old Clock and Watch Shop
C|c|East Wind Mahjong|Tiles, tables, advice|東風麻將|East Wind Mahjong
C|m|Thousand Lanterns|Lanterns, paper, bamboo|千燈行|Thousand Lanterns Shop
C|m|Lucky Cat Bazaar|Toys, silk, postcards|招財貓百貨|Lucky Cat Emporium
K|c|Wind & Water Goods|Pots, plants, mirrors|風水用品|Feng Shui Supplies
K|c|Bamboo Housewares|Steamers, woks, stools|竹子家品|Bamboo Housewares
CK|c|Everything Store|If we lack it, you do not need it|百貨小店|Little Department Store
K|c|Happy Child Toys|Toys, books, stickers|快樂兒童玩具|Happy Child Toys
L|b|Nuts, Bolts & Advice|Hardware, paint, keys cut
L|c|Third Drawer Hardware|Keys, locks, light bulbs
L|c|Unlock & Recharge|Phones fixed in an hour
L|v|Wheels Wanted Cart Repair|Strollers, carts, walkers
L|c|Buttons to Batteries|Dollar goods and up
## general:gallery
*|v|White Wall, Small Door|Gallery and framing
*|v|Bent Easel|Paintings by locals
*|h|The Tiny Museum|Of whatever we like
V|v|Leftover Paint|Gallery open late
M|p|Galería Manos Amigas|Arte del barrio||Friendly Hands Gallery: art from the neighborhood
M|m|Taller Los Colores|Serigrafía y clases||The Colors Workshop: screen printing and classes
N|g|Easel Street|Oils and watercolors
H|y|Astral Projector Art|Posters, prints, light shows
Y|v|Room Two|Gallery
F|v|Mezzanine Projects|Contemporary work
U|v|Gilt Free Gallery|No pressure to buy
C|b|Ink Bamboo Gallery|Scrolls and seals carved|墨竹畫廊|Ink Bamboo Gallery
L|v|Room for Paint|Neighborhood art studio
## general:office
## lunch
*|v|Lettuce & Ladle|Salads • Soups • Bowls
*|c|Bowl Movement Poke|Fish, rice, regret nothing
*|b|The Rolled Sleeve|Wraps and burritos
*|c|Hot Minute Noodles|Broth in sixty seconds
*|v|Greens Fee|Salads by the pound
*|m|Falafel Fast Lane|Pita • Plates • Pickles
*|c|Rice to Go Places|Bowls for walking
*|b|Crust Fund|Pizza by the slice
*|v|Toasted Twice|Pressed sandwiches
*|c|Wing It|Fried chicken and slaw
*|m|Burger Weather|Smash patties, thin fries
*|v|Miso Hungry Yet|Soup, rice, tofu
*|c|Gyro Hour|Off the spit since eleven
*|h|Soup of the Hour|Changes when it is gone
F|v|Desk Salad|Eat it at your desk
F|c|Elevator Pitch Deli|Sandwiches, quickly
F|v|Inbox Zero Lunch|Grain bowls • Greens
F|c|Bull Market Poke|Poke bowls, up today
F|v|Eleven Forty-Five|Before the line forms
F|c|Expense Report Bento|Bento boxes
F|v|Quarterly Greens|Salads with returns
F|b|The Two-Minute Reuben|Hot sandwiches
F|c|Merger Bowl|Rice, noodles, both
F|v|Out of Office Juice|Juices • Smoothies
F|c|Floor Eleven Falafel|Going down well
M|m|Tortas El Mero Mero|Tortas • Jugos • Licuados||The Big Boss Tortas: sandwiches, juices, shakes
M|m|Jugos El Tropezón|Jugos y licuados||The Stumble Juices
V|v|Slab & Schmear|Bagels, boiled
L|c|Bánh Mì Góc Phố|Bánh mì • Cà phê||Street Corner Banh Mi
W|c|Pier Pressure Chowder|Chowder to go
## boba
*|m|Pearl Jammed|Milk tea and fruit tea
*|c|Tapioca Moon|Tea • Pearls • Foam
*|h|Fat Straw|You will need it
*|v|Steeped in Debt|Tea, fresh milk, pearls
*|m|Bubble Wrapped|Taro, mango, matcha
*|c|Half Sugar Less Ice|Say it with us
R|c|Jelly on the Side|Grass jelly, pudding, pearls
C|c|Moon Pearl Tea|Fresh milk tea|月珠茶飲|Moon Pearl Tea Drinks
CK|c|Little Cloud Tea|Cheese foam tea|小雲茶飲|Little Cloud Tea Drinks
## sweets
*|p|Scoop Dreams|Ice cream in small batches
*|m|The Cold Shoulder|Frozen yogurt by the ounce
*|h|Sprinkle Season|Which is all year
*|b|Hole Story Donuts|Fresh at five and at two
*|p|Mr. Nougat|Candy, chocolates, licorice
*|v|Cocoa Constantly|Chocolates made here
*|m|Two Scoops Minimum|House rule
*|d|The Fudge Parlor|Fudge • Taffy • Brittle
M|m|Nevería La Nube|Helados y paletas||The Cloud Ice Cream: ice cream and ice pops
M|m|Churros El Remolino|Churros con chocolate||The Whirl Churros
N|p|Gelateria Pian Pianino|Gelato, slowly||Little by Little Gelato
W|m|Saltwater Taffy Tillie|Taffy pulled in the window
H|y|Cosmic Cone|Flavors from out there
CK|c|Sweet Dew Desserts|Mango, sago, black sesame|甘露甜品|Sweet Dew Desserts
## super
*|c|Nine Aisles Market|Everything, alphabetically
*|c|Fogbank Foods|Groceries and good bread
*|b|The Full Larder|Produce • Butcher • Bakery
*|c|Hillside Grocery Co-op|Owned by its shoppers
*|v|Cart & Crate|Fresh food market
M|m|Mercado Las Palmas|Carnes • Frutas • Panadería||Palms Market: meats, fruit, bakery
CK|c|New Harvest Supermarket|Live fish, fresh greens|新豐超級市場|New Harvest Supermarket
## gym
*|c|Gym Dandy|Weights • Classes • Showers
*|c|Heavy Lifting Club|Barbells and good manners
*|v|Uphill Athletic|You are nearly there
*|v|Sweat Equity|Cycle • Row • Recover
*|c|Second Wind Fitness|Open from five
*|v|Barre None|Barre • Pilates • Strength
*|c|The Reluctant Runner|Treadmills with a view
*|v|Inhale Hall|Yoga and breathing
F|c|Corner Office Fitness|Before work, after work
F|v|Lift Lobby|Strength and spin
F|v|The Lunch Hour Workout|Forty minutes, then shower
V|c|Rope & Rafter|Climbing and boxing
S|c|Muscle Memory|Free weights, loud music
L|c|Left Hook Boxing|Gloves provided
## phone
*|c|Bright Signal|Phones • Plans • Repairs
*|c|Full Bars Wireless|Can you hear us
*|v|Glass Half Fixed|Cracked screens repaired
*|c|Charged Up|Phones, tablets, cables
*|v|Pocket Planet|New and used devices
*|c|Socket & Screen|Electronics
M|c|Celulares El Timbre|Celulares y reparación||The Ringtone: cell phones and repairs
CK|c|Good Reception|Phones and plans|好訊號電訊|Good Signal Telecom
L|c|Hello Again Wireless|Prepaid phones
## clinic
*|v|Molar Bear Dental|Kids and grown-ups
*|v|Open Wide Dental Studio|Gentle dentistry
*|v|Purr & Paws Vets|Same day appointments
*|c|Say Ah Family Clinic|Walk-ins until six
*|v|Straight & Narrow Orthodontics|Braces and retainers
*|v|Spine & Dandy|Chiropractic and massage
*|v|Tooth Hurty Dental|New patients welcome
*|v|Needle & Calm|Acupuncture
*|c|Better by Friday|Urgent care
F|v|Lunch Break Dental|In and out by one
F|v|Desk Neck Clinic|Physical therapy
F|c|Quick Checkup|Walk-in medical care
M|c|Dentista Sonrisas|Se habla español||Smiles Dentist: Spanish spoken
M|c|Clínica Buen Día|Medicina familiar||Good Day Clinic: family medicine
CK|c|Good Teeth Dental|New patients welcome|好牙牙科|Good Teeth Dental
C|c|Spring Wind Clinic|Acupuncture and herbs|春風中醫診所|Spring Wind Chinese Medicine
L|c|Open Door Clinic|Checkups without an appointment
## optician
*|c|Read It and Squint|Eye exams and frames
*|v|Eye to Eye Optical|Frames • Lenses • Exams
*|v|Better or Worse|Which one is clearer
*|g|Spectacle & Sons|Opticians
F|v|Fine Print Optical|You will finally read it
H|y|Third Eye Optical|Frames for all three
CK|c|Clear View Optical|Exams and frames|明視眼鏡|Clear View Glasses
## cannabis
*|v|Mellow Fog|Dispensary • 21 and over
*|v|High Street Low Key|Dispensary • ID required
*|v|Fern & Ember|Cannabis • 21 and over
*|v|The Calm Before|Dispensary
*|c|Bud Neighborly|Licensed dispensary
M|v|Hierba Buena Onda|Dispensario • 21+||Good Vibes Herb: dispensary
H|y|Purple Haze-ish|Dispensary • 21 and over
## post
*|c|Parcel Tongue|Mailboxes and shipping
*|c|Signed, Sealed & Shipped|Boxes • Tape • Notary
*|c|Return to Sender|Packing and printing
*|v|Neither Snow Nor Fog|Post office
F|c|Copy That|Printing and binding
F|c|Collate & Staple|Copies while you wait
## cowork
*|v|Desk Mates|Offices by the day
*|v|The Shared Stapler|Coworking and coffee
F|v|Common Ground Floor|Desks • Rooms • Phone booths
F|v|Hot Desk, Cold Brew|Workspace
F|v|Corner Office Club|Memberships
## office
*|c|Tax & Relax|Returns in an hour
*|c|Uphill Realty|Views extra
*|c|Bay Window Realty|Homes, sold and let
*|v|Rainy Day Insurance|Auto • Home • Renters
*|v|Wander & Sons Travel|Tickets and tours
*|c|Wills & Won'ts|Law office
*|c|Temp Agency of Record|Mondays covered
F|g|Pound & Foolish LLP|Accountants
F|v|Gable & Lease|Commercial property
F|v|Fine Print & Partners|Attorneys
M|c|Impuestos Sin Lágrimas|Taxes • Notary • Copies||Taxes Without Tears
C|c|Four Seas Insurance|Auto, home, shop|四海保險|Four Seas Insurance
CK|c|Open Road Travel|Tickets and tours|大路旅行社|Open Road Travel Agency
L|c|Forms & Stamps|Notary, copies, translations
## pet
*|m|Whiskers & Wicks|Cat things and candles
*|h|Good Dog Supply|He is a good dog
*|v|The Wet Nose|Food • Treats • Baths
*|m|Bath Hounds|Dog grooming
*|v|Wag & Bone|Provisions for pets
*|p|Purrfectly Reasonable|Cat supplies
S|v|Pup & Circumstance|Collars, treats, bow ties
M|m|Mascotas El Bigote|Alimento y accesorios||The Whisker Pets: food and accessories
R|c|Avenue Aquarium|Fish, snails, castles
## hardware
*|c|Left-Handed Hammer|Hardware and housewares
*|b|Hinge & Bracket|Tools • Paint • Keys
*|c|Righty Tighty|Hardware
CK|c|Iron Bridge Hardware|Tools, pots, keys cut|鐵橋五金|Iron Bridge Hardware
## gift
*|p|Regift Shop|Nobody will know
*|v|Card & Candle|Paper, wax, wit
*|m|The Toy Department|For ages up to 99
*|h|Kept Things|Small gifts
*|v|Pencil Skirt & Notebook|Stationery
F|v|Last Minute Gifts|Open until your train
F|p|Thank You Notes|Cards and wrapping
## home
*|v|Slow Sofa|Furniture
*|c|The Better Mattress|Lie down, nobody minds
*|v|Lampblack & Linen|Lighting and textiles
*|g|Rug & Reason|Carpets washed and mended
*|v|Kiln Room|Tiles for kitchens and baths
*|c|Pots & Plans|Kitchen design
*|v|Shelf Awareness|Shelving, mostly
Y|v|Quiet Chair|Furniture
M|m|Muebles La Siesta|Camas y sofás||The Nap Furniture: beds and sofas
F|v|Long Table|Furniture for rooms with views
F|v|Oak & Hollow|Modern furniture
CK|c|Bright Hall Furniture|Beds, tables, cabinets|明堂傢俬|Bright Hall Furniture
## jewelry
*|g|Carat & Stick|Rings • Repairs
*|g|Tick & Tock|Clocks and watches mended
*|d|Ring Twice|Engagement rings
*|g|Silver Lining Jewelers|Bought, sold, repaired
F|g|Facet & Daughter|Diamonds since breakfast
F|d|The Pearl Standard|Fine jewelry
M|p|Joyería La Estrellita|Oro, plata, compostura||The Little Star Jewelry: gold, silver, repairs
C|g|Green Jade Jewelry|Bangles, rings, pendants|翠玉珠寶|Green Jade Jewelry
C|g|Gold Phoenix Jewelry|24 karat gold and jade|金鳳珠寶|Gold Phoenix Jewelry
T|c|Good as New Pawn|Guitars and wedding rings
## deli
*|b|Brine & Dandy|Pickles • Pastrami • Rye
*|p|The Cheese Stands Alone|Cheese and crackers
*|b|Rind & Repeat|Cheesemonger
*|w|Prime Suspect Meats|Butcher
*|h|Holy Smoked Fish|Smoked fish counter
N|g|Salumeria Fratelli Mangiagatti|Salami • Olives • Bread||Mangiagatti Brothers Deli
M|m|Carnicería El Novillo|Carnes frescas||The Steer Meats: fresh meat
CK|c|South Sea Dried Seafood|Scallops and mushrooms|南洋海味|South Sea Dried Seafood
## wine
*|g|Cork & Bottle Rocket|Wine and spirits
*|c|Hilltop Liquors|Beer • Wine • Ice
*|v|Slope & Cellar|Small growers
*|p|The Tipsy Grape|Tastings on Thursdays
*|c|Last Call Liquors|Until two
*|n|Night Cap Liquor|Beer • Wine • Snacks
F|g|Bin Ninety-One|Wine by the glass and case
L|c|Lucky Penny Liquors|Beer • Wine • Lottery
## cleaner
*|c|Pressed for Time|Dry cleaning • Alterations
*|c|Spotless Reputation|Same day cleaners
*|p|A Stitch in Nine|Tailor and alterations
*|c|Shirt Tales|Shirts laundered
*|v|Sole Mates|Shoe repair
*|c|Clean Getaway|In by nine, out by five
F|c|Suit Yourself|Cleaners • Tailor
F|c|Starch & Finch|Shirts by tomorrow
F|c|Well Heeled|Shoes shined and mended
CK|c|White Crane Cleaners|Dry cleaning|白鶴乾洗|White Crane Dry Cleaning
M|m|Sastrería El Dedal|Arreglos y composturas||The Thimble Tailors: alterations and repairs
## studio
*|v|Downward Fog Yoga|Classes every morning
*|p|Two Left Feet|Ballroom for beginners
*|c|Bow & Arrow Dojo|Karate • Judo • Manners
*|h|Little Scribbles|Preschool
*|m|Do Re Me Too|Music lessons
*|v|Clay Date|Pottery for beginners
M|m|Baile Buen Paso|Salsa • Bachata • Cumbia||Good Step Dance
CK|c|Crane Style Kung Fu|Classes for all ages|鶴拳武館|Crane Boxing Hall
## tattoo
*|y|Skin Deep-ish Tattoo|Think it over first
*|w|Permanent Decision Tattoo|Walk-ins Friday
*|d|Inkling|Tattoo • Piercing
*|y|Madame Maybe|Palms and cards read
M|m|Tatuajes La Tinta|Citas y sin cita||The Ink Tattoos
## auto
*|c|Clutch Situation|Brakes • Clutches • Oil
*|b|Bay Bridge Brakes & Then Some|Auto repair
*|c|Dent & Sons|Body shop
*|m|Smog & Mirrors|Smog check
*|c|Wheel Be Fine|Tires and alignment
*|c|Spare Me|Tires • Batteries
M|m|Taller El Tornillo|Frenos • Motores • Llantas||The Screw Garage: brakes, engines, tires
L|c|Garage Sail|Auto repair
`;
/** Old-style names made of an auspicious pair and a trade, the way real Chinatown signs are made. Stems: script, Cantonese spelling, meaning. */
export const STEMS: [string, string, string][] = [['福興', 'Fook Hing', 'blessing and rising'], ['永泰', 'Wing Tai', 'ever peaceful'], ['利源', 'Lee Yuen', 'source of gain'], ['順和', 'Shun Wo', 'smooth and in harmony'], ['廣生', 'Kwong Sang', 'broad livelihood'], ['德華', 'Tak Wah', 'virtue and splendor'], ['合發', 'Hop Fat', 'prosper together'], ['天祥', 'Tin Cheung', 'heaven-sent luck'], ['萬豐', 'Man Fung', 'ten thousand harvests'], ['寶興', 'Bo Hing', 'treasure and rising'], ['同德', 'Tung Tak', 'shared virtue'], ['美珍', 'Mei Zhen', 'beautiful treasure'], ['金輝', 'Gum Fai', 'golden glow'], ['恆昌', 'Hang Cheong', 'lasting prosperity'], ['瑞雲', 'Sui Wan', 'lucky cloud'], ['長樂', 'Cheung Lok', 'long joy'], ['南星', 'Nam Sing', 'southern star'], ['仁和', 'Yan Wo', 'kind and peaceful']];
/** What the pair stands in front of: script, English, tag line. */
export const KINDS: Record<string, [string, string, string][]> = {
  restaurant: [['飯店', 'Restaurant', 'Lunch plates • Take out'], ['燒臘', 'Barbecue', 'Roast duck • Roast pork'], ['麵家', 'Noodle House', 'Wonton • Beef brisket'], ['茶樓', 'Tea House', 'Dim sum from seven'], ['海鮮酒家', 'Seafood', 'Live crab and lobster']],
  grocery: [['菜市場', 'Produce', 'Fresh vegetables and fruit'], ['海味', 'Dried Seafood', 'Scallops • Mushrooms'], ['肉食公司', 'Meat Company', 'Fresh pork daily'], ['超級市場', 'Supermarket', 'Rice • Oil • Tea']],
  general: [['藥材行', 'Herbs', 'Herbs weighed to order'], ['珠寶', 'Jewelry', 'Jade • Gold • Repairs'], ['百貨', 'Trading Co.', 'Housewares and gifts'], ['禮品', 'Gifts', 'Gifts, toys, fans'], ['參茸行', 'Ginseng', 'Ginseng and teas']],
  bakery: [['餅家', 'Bakery', 'Buns • Tarts • Cakes']], cafe: [['茶莊', 'Tea Co.', 'Fine teas by the ounce'], ['冰室', 'Coffee Shop', 'Milk tea and toast']], beauty: [['髮廊', 'Hair Salon', 'Cut • Perm • Color'], ['理髮', 'Barber', 'Haircuts, no waiting']],
  laundry: [['洗衣', 'Laundry', 'Wash and fold']], clothes: [['綢緞', 'Silks', 'Silk and brocade'], ['洋服', 'Tailors', 'Suits made to measure']], bank: [['銀行', 'Bank', 'Safe deposit boxes']], books: [['書局', 'Books', 'Books and newspapers']], pharmacy: [['藥房', 'Pharmacy', 'Prescriptions filled']], bar: [['酒吧', 'Cocktails', 'Open till two']], hotel: [['旅館', 'Hotel', 'Rooms upstairs']], flowers: [['花店', 'Florist', 'Orchids and lilies']], bike: [['單車', 'Cycles', 'Repairs']], jewelry: [['珠寶', 'Jewelry', 'Jade • Gold • Repairs']], gift: [['禮品', 'Gifts', 'Gifts, toys, fans'], ['百貨', 'Trading Co.', 'Housewares and gifts']], lunch: [['燒臘', 'Barbecue', 'Roast duck • Roast pork'], ['麵家', 'Noodle House', 'Wonton • Beef brisket']], boba: [['茶飲', 'Tea Drinks', 'Milk tea • Fruit tea']], sweets: [['甜品', 'Desserts', 'Mango • Sesame • Almond']], clinic: [['牙科', 'Dental', 'New patients welcome'], ['中醫診所', 'Acupuncture', 'Herbs and needles']], office: [['保險', 'Insurance', 'Auto • Home • Shop'], ['旅行社', 'Travel', 'Tickets and tours']], super: [['超級市場', 'Supermarket', 'Rice • Oil • Tea']],
  deli: [['海味', 'Dried Seafood', 'Scallops • Mushrooms'], ['肉食公司', 'Meat Company', 'Fresh pork daily']], cleaner: [['乾洗', 'Cleaners', 'Dry cleaning']], hardware: [['五金', 'Hardware', 'Tools • Pots • Keys']], phone: [['電訊', 'Wireless', 'Phones • Plans']], optician: [['眼鏡', 'Optical', 'Eye exams']], home: [['傢俬', 'Furniture', 'Beds • Tables']], gallery: [['畫廊', 'Gallery', 'Scrolls and prints']], wine: [['酒莊', 'Wine & Liquor', 'Beer • Wine • Spirits']], studio: [['武館', 'Kung Fu', 'Classes for all ages']]
};
export interface Shop { trade: string; room: string; hoods: string; style: string; name: string; tag: string; native: string; means: string; /** A chain's own colours: sign, letters. */ paint?: [number, number]; /** A real shop: under its name stands only what it is, never a slogan, a price or a joke of ours, and it is never shut for good. */ real?: true; /** Its kitchen is from far outside Asia: no pagoda roof and lanterns, not even in Chinatown. */ west?: boolean; /** Word on its small sign and in its window, and the same in Chinese. */ word?: string; zh?: string }
export const SHOPS: Shop[] = []; { let trade = '', room = ''; for (const l of NAMES.split('\n')) { if (l.startsWith('## ')) { [trade, room = ''] = l.slice(3).split(':'); continue; } if (!l) continue; const [hoods, style, name, tag, native = '', means = ''] = l.split('|'); SHOPS.push({ trade, room, hoods, style, name, tag, native, means }); } }
/** Names of the mixed list that suit a real kind of shop just as well. */
const ALSO: Record<string, string[]> = {
  hardware: ['The Loose Screw Hardware', 'Nuts, Bolts & Dolts', 'Paint the Town', 'Lock, Stock & Bagel', "Grandma's Lightbulbs", 'Bright Side Lamps', 'El Tornillo Suelto', 'Fabulous Hardware', 'Nuts, Bolts & Advice', 'Third Drawer Hardware'],
  gift: ['Paper Weight', 'Kites & Whistles', 'Wrapped Attention', 'Jigsaw & Son', 'Pen Pal Stationers', 'Piñatas Dale Dale', 'Carta & Ceralacca', 'Card Carrying Member', 'Incense & Sensibility', 'Blank', 'The Curious Newt', 'Dinosaur Post Office', 'Matryoshka Attic', 'Seas the Day Souvenirs', 'I Left My Hat Here', "Barnacle Betty's Knots", 'Ribbon & Rye', 'Kami to Ito', 'Maneki Goods', 'Cloud Dragon Arts', 'House of Kites', 'Thousand Lanterns', 'Lucky Cat Bazaar', 'Four Treasures', 'Happy Child Toys', 'Ink About It'],
  home: ['Odds & Ends Meet', 'Nine Objects', 'Tidy Little House', 'Merriweather Lamps', 'Everything & a Bucket', 'Bamboo Housewares', 'Wind & Water Goods', 'Reclaimed & Renamed', 'The Little Knife'],
  gallery: ['White Wall, Small Door', 'Bent Easel', 'The Tiny Museum', 'Leftover Paint', 'Galería Manos Amigas', 'Taller Los Colores', 'Easel Street', 'Astral Projector Art', 'Room Two', 'Mezzanine Projects', 'Gilt Free Gallery', 'Ink Bamboo Gallery', 'Room for Paint', 'Fig. 1 Frames'],
  studio: ['Rent-a-Ukulele', 'Sitar Heroes'], phone: ['Cracked It', 'Dial Again Phones', 'Unlock & Recharge'], lunch: ['Big Pickle Sandwiches', 'Desk Lunch Deli', 'Bowl & Briefcase', 'Fifteen Minute Noodles', 'Falafel Compass', 'Banh Mi Oh My']
}; for (const [trade, l] of Object.entries(ALSO)) for (const n of l) { const s = SHOPS.find(s => s.name === n); if (s) SHOPS.push({ ...s, trade, room: '' }); }
/** Chains: what carries a chain's name in the real city carries the same invented one everywhere, the biggest of each trade first. Name, line, lettering, colours of the sign and of what is on it. None of them looks like a real one. */
export const CHAINS: Record<string, [string, string, string, number, number][]> = {
  coffee: [['Kettle & Compass', 'Coffee • Tea • Cold brew', 'v', 0x7a3a22, 0xf4e4c4], ['Tidewater Coffee', 'Roasted by the bay', 'v', 0x24485c, 0xf0e6d2], ['Sparrow & Steam', 'Espresso to go', 'p', 0xd8cbb0, 0x4a2a22], ['Long Shadow Coffee', 'Slow roasted', 'v', 0x2a2a2c, 0xe8dcc0], ['Penny Loaf Café', 'Bagels • Coffee', 'b', 0xb8602a, 0xfff0d8], ['Morningside Roasters', 'Since this morning', 'v', 0x8a9a7a, 0x23302a]],
  bank: [['Harborlight Bank', 'Open Saturdays', 'c', 0x1f5f5c, 0xf2ead6], ['Pacific Penny Bank', 'Small change welcome', 'c', 0xb8722a, 0xfff4e0], ['Union Slope Bank', 'Homes • Business • Savings', 'c', 0x5a2f5a, 0xf4e8f0], ['Seventh Hill Bank', 'Low rates, high ground', 'c', 0x4a6a38, 0xf2f0dc], ['Bridge & Bay Bank', 'Owned by its neighbors', 'v', 0x54504a, 0xf0dca0], ['Evergreen Pine Bank', 'Long life to your savings', 'c', 0x2a5a48, 0xf0d890], ['Fathom Savings', 'Deep reserves', 'v', 0x34406a, 0xe8e6da]],
  pharmacy: [['Goodfoot Drugs', 'Prescriptions • Photos • Snacks', 'c', 0xe8e0cc, 0x2a5f7a], ['The Corner Cure', 'Pharmacy and sundries', 'c', 0x3a7a5e, 0xf4f0e0]], super: [['Larkfield Market', 'Food for every street', 'c', 0x4a6a34, 0xf6eed6], ['Daily Acre', 'Groceries', 'c', 0xb84a2c, 0xfff0dc], ['Nine Baskets', 'Fresh food market', 'm', 0x3a5a7a, 0xf4e8c8], ['Harvest Row', 'Produce • Bakery • Deli', 'v', 0x6a4a30, 0xf0e4c8]],
  grocery: [['Dot & Dash', 'Open all hours', 'c', 0x34547a, 0xf4ecd8], ['Night Owl Mart', 'Snacks • Coffee • Ice', 'c', 0xc8882a, 0x2a2420]], lunch: [['Burger Harbor', 'Burgers • Fries • Shakes', 'c', 0x9a3a2a, 0xf8ecd4], ['Tortilla Tide', 'Burritos • Bowls', 'c', 0xb8662a, 0xfff2dc], ['The Bread Office', 'Sandwiches', 'b', 0x5a4a34, 0xf4e4c0], ['Golden Drumstick', 'Fried chicken', 'c', 0xc89a34, 0x5a2420], ['Garden Variety', 'Salads', 'v', 0x5a7a4c, 0xf4f2e2], ['Slice Station', 'Pizza by the slice', 'c', 0x8a2f3a, 0xf6ead8], ['Pronto Poke Bar', 'Bowls', 'v', 0x2f7a80, 0xf2f0e4], ['Noodle Minute', 'Hot and quick', 'c', 0x3a3a44, 0xf0c870], ['Pita Pocket Kitchen', 'Pita • Plates', 'v', 0xd0c4a4, 0x4a3a28], ['Sub Level Three', 'Long sandwiches', 'c', 0x4a5a34, 0xf4e8b8]],
  restaurant: [['Griddle & Grace', 'Pancakes at any hour', 'c', 0xb87a2a, 0xfff4e0], ['Pagoda Grove', 'Noodles and dumplings', 'c', 0x8a2f28, 0xf4e0b0], ['Hearth & Anchor', 'Grill', 'v', 0x34424c, 0xf0e4cc], ['Pizza Parade', 'Deep and thin', 'm', 0x9a3428, 0xf8ecd0]], sweets: [['Scoop Street', 'Ice cream', 'p', 0xd8a0a4, 0x5a2434], ['Dunk & Glaze', 'Donuts • Coffee', 'm', 0xc87a3c, 0xfff2e0], ['Swirl & Spoon', 'Frozen yogurt', 'h', 0x7aa49a, 0x24403c]],
  boba: [['Pearl Parade', 'Milk tea', 'm', 0x8a5a3a, 0xf8ead0], ['Jade Straw', 'Tea and pearls', 'c', 0x4a8a6c, 0xf6f2e0], ['Tea Orbit', 'Fruit tea • Foam', 'v', 0x5a4a7a, 0xf2eaf4]], bakery: [['Butter & Bridge', 'Bakery and coffee', 'v', 0x3a4a54, 0xf2e2bc], ['Crumbline Bakery', 'Since five this morning', 'p', 0xd8c8a4, 0x5a3424]],
  clothes: [['Fold & Form', 'Clothing', 'v', 0xe4dfd2, 0x2a2a2c], ['Northfog Outfitters', 'Jackets and gear', 'c', 0x3a4a3a, 0xf0e8d4], ['Sole Street', 'Shoes', 'c', 0x34343a, 0xf0b060], ['Denim Harbor', 'Jeans', 'b', 0x34486a, 0xf0e6d0], ['Plain Thread', 'Everyday clothes', 'v', 0xc8bca4, 0x33302c], ['Merit & Moss', 'Women • Men', 'v', 0x5a6450, 0xf0ead8], ['Stride Yard', 'Running shoes', 'c', 0x2f6a78, 0xf4f0e4], ['Little Anchor', 'Kids clothes', 'm', 0xc8743c, 0xfff2e0], ['Velvet Rail', 'Evening wear', 'd', 0x4a2438, 0xe8c890], ['Common Cuff', 'Shirts and suits', 'v', 0x2f3440, 0xe8e0cc]],
  phone: [['Hello Line', 'Phones • Plans', 'c', 0x2f6a72, 0xf4f2e6], ['Talkwell', 'Mobile', 'c', 0x8a4a2f, 0xf8eedc], ['Pocket Planet', 'Phones and tablets', 'v', 0x3a3a40, 0xf0e8d8]], gym: [['Steady Fitness', 'Open day and night', 'c', 0x343a40, 0xf0a848], ['Iron Gull Gym', 'Weights • Pool • Classes', 'c', 0x7a2f28, 0xf4e8d4], ['Hillclimb Cycle Studio', 'Forty-five minutes', 'v', 0x2a2a2e, 0xe8d8b0], ['Stretch & Stone', 'Yoga • Pilates', 'v', 0xb8b09a, 0x34383a]],
  hotel: [['Hotel Fairwater', 'Rooms and suites', 'g', 0x34302c, 0xe0b060], ['The Quayside Hotel', 'Rooms with a breeze', 'v', 0x2f4450, 0xf0e4c8], ['Lanternhouse Hotel', 'Lobby bar open', 'd', 0x4a2a28, 0xe8c080], ['Bayline Inn', 'Kitchens • Parking', 'c', 0x4a6470, 0xf4f0e0], ['Hotel Corvina', 'Rooms • Restaurant', 'v', 0x3a3a3c, 0xe8dcc4]], beauty: [['Snip Society', 'Haircuts, walk right in', 'c', 0x3a5a64, 0xf4ecdc], ['Lash & Lantern', 'Brows • Lashes', 'v', 0xd4b4a8, 0x4a2a30], ['Smooth Harbor', 'Wax bar', 'v', 0x7a9a94, 0x24302e], ['Glow Foundry', 'Skin and make-up', 'v', 0x2e2c30, 0xe8c8b0]],
  clinic: [['Carewell Walk-in', 'Doctors, no appointment', 'v', 0x3f7f88, 0xf4f2ea], ['Bright Bite Dental', 'New patients welcome', 'v', 0xe4e0d4, 0x2f6a7a]], optician: [['Clear Day Optical', 'Frames • Exams', 'v', 0x34504a, 0xf2ecd8], ['Third Row Eyewear', 'Now you can see', 'v', 0xd8d0bc, 0x2c2c30]], post: [['The Mail Shelf', 'Boxes • Shipping • Print', 'c', 0x8a5a2c, 0xfff2dc], ['Box & Label', 'Packing and shipping', 'c', 0x4a4a6a, 0xf2ecdc], ['Neighborhood Post Office', 'Stamps • Parcels', 'c', 0xd8d2c2, 0x5a3430]],
  home: [['Slumber Harbor', 'Mattresses', 'c', 0x3f4f74, 0xf2ecda], ['Table & Tide', 'Furniture', 'v', 0xd4ccba, 0x34302c], ['Copper Ladle', 'Everything for the kitchen', 'v', 0x8a4c30, 0xf6ead4]], deli: [['Honeycomb Provisions', 'Cheese • Olives • Bread', 'v', 0x9a7430, 0xfff4dc]], wine: [['Barrel & Bay', 'Beer • Wine • Spirits', 'c', 0x5a2430, 0xf4e4cc]], cannabis: [['Mossgate', 'Dispensary • 21 and over', 'v', 0x34443c, 0xe8e4d0], ['Soft Landing', 'Dispensary', 'v', 0xd4ccb8, 0x3a4a40]],
  pet: [['Paw & Order', 'Food • Toys • Baths', 'c', 0x2f6470, 0xf6eeda], ['Biscuit Hour', 'For dogs and cats', 'm', 0xb8783a, 0xfff2de]], hardware: [['Hammer & Hill', 'Hardware', 'c', 0x7a3428, 0xf6ead4], ['Shade Card', 'Paint and wallpaper', 'c', 0x34607a, 0xf4ecd8]], office: [['Umbrella Mutual', 'Insurance', 'c', 0x4a5a74, 0xf2ecdc], ['Tally Tax', 'Returns done right', 'c', 0x5a7040, 0xf4f0dc], ['Slope & Key Realty', 'Homes', 'v', 0x2e3034, 0xe8d8b0], ['Send It Home', 'Money transfer', 'c', 0xb88a2c, 0x2e2620]], cowork: [['The Shared Table', 'Offices by the month', 'v', 0x34383c, 0xf0dcb0]], jewelry: [['Cove & Carat', 'Jewelers', 'g', 0x2a3440, 0xe0c080]],
  auto: [['Quick Axle', 'Oil • Tires • Brakes', 'c', 0xc06a24, 0xfff0d8], ['Tread & True', 'Tires', 'c', 0x3a4450, 0xf0c860]], gift: [['Paper Lantern Party', 'Cards • Balloons', 'm', 0xb84a5a, 0xfff0e0]], books: [['Bent Page Books', 'Books and records', 'w', 0x5a3a28, 0xf2dcae]], laundry: [['Suds Yes', 'Coin laundry', 'c', 0x3f7a94, 0xf4f2e8]], flowers: [['Stem & Stem', 'Flowers', 'p', 0x5a7a5c, 0xf6efdc]], bike: [['Spoke & Word', 'Bicycles', 'c', 0x2f5a50, 0xf4e8c8]], cleaner: [['Collar Me Clean', 'Dry cleaners', 'c', 0x4a6a80, 0xf4f0e4]], studio: [['Small Wonders', 'Preschool', 'm', 0x4a8a8c, 0xfff4e0]]
};
/** Names by rule for the thousandth café: one of FIRST before one of these, with its line. */
export const FIRST = ['Marlow', 'Fogline', 'Junco', 'Copperline', 'Tilda', 'Three Herons', 'Hollis', 'Switchback', 'Oriel', 'Pennywhistle', 'Medlar', 'Lantern Row', 'Odell', 'Saltgrass', 'Cypress Lane', 'Bellweather', 'Mica', 'Tin Roof', 'Gable', 'Perla', 'Windowsill', 'Thistle', 'Ferry Lane', 'Oakum', 'Gray Heron', 'Sundial', 'Paper Crane', 'Wickett', 'Anselm', 'Pocketknife', 'Northlight', 'Gingham', 'Halyard', 'Velma', 'Red Kite', 'Mulberry', 'Stairway', 'Bramble', 'Foxglove', 'Harrow', 'Lucky Fern', 'Paper Boat', 'Corduroy', 'Tidepool', 'Hollyhock', 'Tessel', 'Slate & Pine', 'Winnow', 'Quill', 'Little Bridge', 'Ardent', 'Bell Jar', 'Hazel', 'Tumbleweed', 'Sea Lantern', 'Old Rope', 'Damson', 'Moth & Lamp', 'Kestrel', 'Outlook'],
  FIRST_ES = ['La Golondrina', 'El Farol', 'Las Tres Hermanas', 'El Girasol', 'La Esquina', 'Doña Lupe', 'El Venado', 'La Orquídea', 'San Telmo', 'La Fortuna', 'El Molino', 'Los Naranjos', 'La Marea', 'El Colibrí', 'La Campana', 'Don Chema'];
export const MADE: Record<string, [string, string][]> = {
  cafe: [['Coffee', 'Espresso • Pastries'], ['Café', 'Breakfast and lunch'], ['Coffee Bar', 'Beans by the pound'], ['Tea Room', 'Tea • Toast'], ['Espresso', 'In and out']], restaurant: [['Kitchen', 'Lunch • Dinner'], ['Grill', 'Steaks • Fish • Greens'], ['Thai Kitchen', 'Noodles • Curries'], ['Pizzeria', 'Wood oven'], ['Curry House', 'Tandoor • Biryani'], ['Noodle House', 'Soup and dumplings'], ['Sushi', 'Lunch • Dinner • To go'], ['Table', 'Supper from five'], ['Diner', 'Breakfast all day'], ['Supper Club', 'Dinner and drinks'], ['Brasserie', 'Oysters • Steak frites']],
  lunch: [['Sandwiches', 'Hot and cold'], ['Salad Bar', 'By the pound'], ['Burgers', 'Fries • Shakes'], ['Bowls', 'Rice • Greens • Grains'], ['Deli', 'Lunch to go'], ['Burritos', 'Tacos • Bowls'], ['Slice Shop', 'Pizza by the slice']], bar: [['Tavern', 'Cold beer'], ['Bar', 'Cocktails till two'], ['Saloon', 'Beer • Whiskey'], ['Lounge', 'Drinks and records'], ['Taproom', 'Twenty taps']], grocery: [['Market', 'Groceries • Beer • Wine'], ['Corner Store', 'Open late'], ['Grocery', 'Produce • Deli']],
  super: [['Food Market', 'Groceries'], ['Fresh Market', 'Produce • Bakery']], clothes: [['Clothing', 'New and vintage'], ['Shoes', 'Boots • Sneakers'], ['Dry Goods', 'Shirts • Socks • Coats'], ['Boutique', 'Dresses and more'], ['Outfitters', 'Coats for July']], beauty: [['Salon', 'Cut • Color'], ['Nails', 'Manicure • Pedicure'], ['Hair Studio', 'By appointment or luck'], ['Barber Shop', 'Haircuts • Shaves'], ['Day Spa', 'Facials • Massage'], ['Beauty Bar', 'Brows • Lashes']], laundry: [['Laundromat', 'Wash • Dry • Fold'], ['Wash House', 'Coin laundry']], cleaner: [['Cleaners', 'Dry cleaning'], ['Tailor Shop', 'Alterations'], ['Shoe Repair', 'Heels while you wait']],
  bakery: [['Bakery', 'Bread • Cakes'], ['Pâtisserie', 'Tarts and croissants'], ['Bread Co.', 'Sourdough']], bank: [['Bank', 'Savings and loans'], ['Credit Union', 'Members first']], books: [['Books', 'New and used'], ['Records', 'Vinyl bought and sold'], ['Comics', 'New on Wednesdays']], general: [['Variety', 'A bit of everything'], ['Goods', 'Open daily'], ['Supply', 'Ask inside']], gift: [['Gifts', 'Cards and small things'], ['Paper Goods', 'Cards • Pens'], ['Toys', 'For all ages']], pharmacy: [['Pharmacy', 'Prescriptions'], ['Drug Store', 'Prescriptions • Sundries']], hotel: [['Hotel', 'Rooms'], ['Inn', 'Rooms by the night'], ['House Hotel', 'Lobby bar']],
  bike: [['Cycles', 'Sales • Repairs'], ['Bike Shop', 'Flats fixed']], flowers: [['Flowers', 'Fresh cut daily'], ['Florist', 'We deliver']], boba: [['Tea House', 'Milk tea • Pearls'], ['Boba', 'Tea • Foam • Pearls']], sweets: [['Ice Cream', 'Cones • Sundaes'], ['Donuts', 'Fresh all day'], ['Chocolates', 'Made here'], ['Frozen Yogurt', 'By the ounce']], coffee: [['Coffee', 'Espresso to go'], ['Roasters', 'Coffee • Pastries']], gym: [['Fitness', 'Weights • Classes'], ['Athletic Club', 'Members and guests'], ['Pilates', 'Small classes'], ['Boxing Gym', 'Gloves provided']], phone: [['Wireless', 'Phones • Plans'], ['Phone Repair', 'Screens while you wait'], ['Electronics', 'Cameras • Audio']],
  clinic: [['Dental', 'New patients welcome'], ['Dental Group', 'Family dentistry'], ['Medical Group', 'By appointment'], ['Physical Therapy', 'Backs • Knees'], ['Animal Hospital', 'Cats and dogs'], ['Acupuncture', 'Walk-ins welcome']], optician: [['Optical', 'Eye exams • Frames'], ['Eyewear', 'Glasses']], cannabis: [['Dispensary', '21 and over'], ['Collective', 'Cannabis • ID required']], post: [['Mail & Copy', 'Boxes • Shipping'], ['Print Shop', 'Posters • Cards']], cowork: [['Workspace', 'Desks and rooms'], ['Offices', 'Suites by the month']], office: [['Realty', 'Homes and flats'], ['Insurance', 'Auto • Home'], ['Tax & Notary', 'While you wait'], ['Law Offices', 'By appointment'], ['Travel', 'Tickets and tours'], ['Escrow', 'Sign here']],
  gallery: [['Gallery', 'Open Wednesday to Sunday'], ['Fine Art', 'Paintings and prints'], ['Framing', 'Pictures framed'], ['Antiques', 'Bought and sold']], pet: [['Pet Supply', 'Food • Treats'], ['Dog Wash', 'Self service']], hardware: [['Hardware', 'Keys • Tools • Paint'], ['Paint & Tile', 'Colors mixed'], ['Lighting', 'Lamps and shades']], home: [['Furniture', 'Sofas • Tables'], ['Interiors', 'For every room'], ['Rugs', 'Washed and mended'], ['Kitchen & Bath', 'Showroom']], jewelry: [['Jewelers', 'Rings • Watches • Repairs'], ['Watch Repair', 'Batteries while you wait'], ['Fine Jewelry', 'Gold and silver']], deli: [['Cheese Shop', 'Cut to order'], ['Meats', 'Butcher'], ['Provisions', 'Olives • Oil • Bread'], ['Fish Market', 'Off the boat']], wine: [['Wine & Spirits', 'Beer • Wine'], ['Liquors', 'Open late'], ['Bottle Shop', 'Small growers']],
  studio: [['Dance Studio', 'Classes for all ages'], ['Yoga', 'Mats provided'], ['Music School', 'Piano • Guitar • Voice'], ['Preschool', 'Ages two to five'], ['Martial Arts', 'First class free']], tattoo: [['Tattoo', 'Walk-ins welcome'], ['Piercing', 'By appointment']], auto: [['Auto Repair', 'Brakes • Oil • Smog'], ['Tire & Brake', 'Alignment'], ['Body Shop', 'Dents and paint'], ['Motorworks', 'Repairs']]
};
/** In whose hand such names are lettered (pen.ts, glyphs.mjs). */
export const HANDS: Record<string, string> = { '': 'vcpb', bar: 'gbp', hotel: 'gd', bank: 'cg', office: 'cv', clinic: 'v', jewelry: 'g', gallery: 'v', gym: 'cv', auto: 'cb', cannabis: 'v', phone: 'c', super: 'cb', restaurant: 'vphg', cafe: 'vph', bakery: 'ph', lunch: 'cvb' };
/** What stands over the door of an office tower or an apartment house. */
export const LOBBY = ['ONE HALYARD', 'THE LEDGER BUILDING', 'FOGHORN TOWER', 'TWO HERONS PLAZA', 'THE ALDER', 'THE MASTHEAD', 'KESTREL HOUSE', 'PIERSIDE LOFTS', 'THE WINDLASS', 'COPPER TOWER', 'THE CHANDLERY', 'NORTHLIGHT', 'THE BALUSTRADE', 'HARBOR EXCHANGE', 'THE TIDEWATER', 'SLATE HOUSE'];
export const MADE_ES: Record<string, [string, string][]> = { restaurant: [['Taquería', 'Tacos • Burritos • Tortas'], ['Restaurante', 'Comida casera'], ['Pupusería', 'Pupusas y tamales'], ['Mariscos', 'Camarones • Ceviche']], lunch: [['Taquería', 'Para llevar'], ['Tortas', 'Tortas y jugos']], cafe: [['Café', 'Café y pan dulce']], bakery: [['Panadería', 'Pan dulce • Pasteles']], grocery: [['Mercado', 'Frutas y verduras'], ['Abarrotes', 'Productos latinos']], deli: [['Carnicería', 'Carnes frescas']], beauty: [['Salón', 'Cortes y color'], ['Peluquería', 'Damas y caballeros'], ['Barbería', 'Cortes']], clothes: [['Ropa', 'Ropa y calzado'], ['Zapatería', 'Botas y zapatos']], jewelry: [['Joyería', 'Oro y plata']], laundry: [['Lavandería', 'Lavado y doblado']], gift: [['Regalos', 'Fiestas y flores']], general: [['Variedades', 'De todo un poco']], phone: [['Celulares', 'Reparación']], sweets: [['Paletería', 'Helados y paletas']], bar: [['Cantina', 'Cerveza fría']] };
/** Small lettering: windows, sandwich boards (chalk, three lines), by trade. */
export const WINDOW: Record<string, string[]> = {
  cafe: ['ESPRESSO • TEA • TOAST', 'BREAKFAST ALL DAY', 'BEANS ROASTED HERE', 'PIE TODAY'], restaurant: ['LUNCH • DINNER • TAKE OUT', 'KITCHEN OPEN TILL TEN', 'FAMILY RECIPES', 'TABLES IN BACK'], bar: ['HAPPY HOUR 4 TO 7', 'COLD BEER', 'COCKTAILS', '21 AND OVER'], grocery: ['PRODUCE • DELI • WINE', 'FRESH EGGS', 'COLD DRINKS', 'SANDWICHES'], clothes: ['NEW ARRIVALS', 'ALTERATIONS', 'END OF SEASON'], beauty: ['WALK-INS WELCOME', 'CUTS • COLOR • SHAVES', 'MANICURE • PEDICURE'],
  laundry: ['WASH • DRY • FOLD', 'LAST WASH 9 PM', 'COIN LAUNDRY'], bakery: ['HOT BREAD AT SEVEN', 'BIRTHDAY CAKES', 'SOURDOUGH'], bank: ['OPEN SATURDAYS', 'HOME LOANS', '24 HOUR TELLER'], books: ['NEW • USED • RARE', 'WE BUY BOOKS', 'READING TONIGHT AT 7'], general: ['OPEN DAILY', 'GIFTS • REPAIRS', 'SALE', 'ASK INSIDE'], pharmacy: ['PRESCRIPTIONS', 'FLU SHOTS TODAY'], hotel: ['VACANCY', 'ROOMS'], bike: ['REPAIRS • RENTALS', 'FLATS FIXED'], flowers: ['FRESH CUT DAILY', 'WE DELIVER'], lunch: ['ORDER HERE', 'SALADS • SANDWICHES • SOUP', 'LUNCH ELEVEN TO THREE', 'TO GO'], boba: ['MILK TEA • FRUIT TEA', 'EXTRA PEARLS FREE'], sweets: ['TWO SCOOPS', 'FRESH TODAY', 'TRY A SPOONFUL'], coffee: ['ESPRESSO • TEA', 'COLD BREW', 'ORDER AHEAD'], super: ['FRESH TODAY', 'OPEN TILL ELEVEN'], gym: ['FIRST CLASS FREE', 'JOIN TODAY', 'OPEN FROM FIVE'], phone: ['SCREENS FIXED', 'NEW PLANS', 'TRADE IN YOUR OLD ONE'], clinic: ['BY APPOINTMENT', 'NEW PATIENTS WELCOME', 'SMILE'], optician: ['EYE EXAMS', 'SECOND PAIR HALF PRICE'], cannabis: ['21 AND OVER', 'ID REQUIRED'], post: ['SHIPPING • BOXES • KEYS', 'COPIES'], cowork: ['DESKS • ROOMS', 'DAY PASS'], office: ['WALK IN', 'NOTARY PUBLIC', 'FREE ADVICE'], gallery: ['OPENING FRIDAY', 'COME IN AND LOOK'], pet: ['TREATS', 'BATHS TODAY'], hardware: ['KEYS MADE', 'PAINT MIXED'], gift: ['CARDS • CANDLES • TOYS', 'WE WRAP'], home: ['FLOOR MODELS', 'WE DELIVER'], jewelry: ['REPAIRS', 'RINGS SIZED'], deli: ['CUT TO ORDER', 'OLIVES • CHEESE'], wine: ['TASTING TODAY', 'COLD BEER'], cleaner: ['SAME DAY', 'ALTERATIONS', 'IN BY NINE'], studio: ['CLASSES DAILY', 'SIGN UP INSIDE'], tattoo: ['WALK-INS WELCOME'], auto: ['BRAKES • OIL', 'SMOG CHECK']
};
/** In the Tenderloin and round about; what hangs in the window of a place that is to let. */
export const WINDOW_L: Record<string, string[]> = { grocery: ['COLD DRINKS', 'WE ACCEPT EBT', 'ATM INSIDE', 'OPEN LATE'], restaurant: ['LUNCH SPECIAL', 'HALAL', 'TO GO', 'OPEN LATE'], laundry: ['COIN LAUNDRY', 'LAST WASH 9 PM', 'DROP OFF SERVICE'], general: ['KEYS MADE', 'OPEN DAILY', 'REPAIRS'], beauty: ['WALK-INS WELCOME', 'HAIRCUTS', 'SENIORS LESS'], hotel: ['ROOMS'] }, LEASE = ['FOR LEASE', 'RETAIL SPACE', 'GROUND FLOOR', 'AVAILABLE NOW'], LEASE_ES = ['SE RENTA', 'LOCAL COMERCIAL'], CLOSED = ['CLOSED', 'CERRADO', 'COMING SOON', 'WE MOVED', 'POST NO BILLS'];
export const WINDOW_ES = ['PARA LLEVAR', 'BIENVENIDOS', 'AGUAS FRESCAS', 'SE HABLA ESPAÑOL', 'PASE USTED'], WINDOW_ZH: Record<string, string[]> = { '': ['歡迎光臨', '營業中'], restaurant: ['早茶點心', '外賣', '燒鴨叉燒'], grocery: ['新鮮蔬菜', '特價水果'], cafe: ['奶茶咖啡', '外賣'], bakery: ['新鮮出爐'], general: ['大減價', '批發零售'], beauty: ['剪髮燙髮'], laundry: ['乾洗濕洗'] };
export const BOARDS: Record<string, string[]> = {
  cafe: ['TODAY|HOT COFFEE|COLD WIND', 'COFFEE|BECAUSE|JULY', 'SOUP|TOAST|SYMPATHY', 'YOU MADE IT|UP THE HILL|HAVE A BUN', 'DOGS WELCOME|PEOPLE|TOLERATED', 'OAT MILK|COW MILK|NO GOAT MILK', 'SMILE|IT IS ONLY|FOG'],
  restaurant: ['SOUP|OF THE DAY|TOMATO', 'LUNCH|SPECIAL|12.50', 'TODAY|CRAB|TOMORROW HASH', 'EAT HERE|MOM|SAID SO', 'PIE|THEN|PLANS'], bar: ['BEER|IS COLD|SO ARE WE', 'QUIZ|TONIGHT|BE CLEVER', 'HAPPY HOUR|ENDS WHEN|FOG DOES'], bakery: ['WARM|BREAD|NOW', 'LAST|CROISSANT|MAYBE'], grocery: ['RIPE|PEACHES|TRUST US', 'EGGS|MILK|GOSSIP'], books: ['COME IN|READ|NAP'], clothes: ['COLD?|WE HAVE|SWEATERS', 'HALF PRICE|FULL|SLEEVES'], flowers: ['SORRY|FLOWERS|5 DOLLARS'], general: ['YES|WE HAVE|THAT', 'COME IN|TOUCH|THINGS'], beauty: ['WALK-INS|ARE|WONDERFUL'], bike: ['FLAT?|WE ARE|HERE'], lunch: ['LUNCH|IS A|RIGHT', 'SOUP|TODAY|LENTIL', 'EAT|SOMETHING|GREEN'], boba: ['TEA|PEARLS|JOY', 'TARO|IS A|COLOR'], coffee: ['HOT|OR ICED|NEVER WARM', 'MONDAY|COFFEE|REPEAT'], sweets: ['ICE CREAM|IN FOG|IS BRAVE', 'ONE|MORE|SCOOP'], gym: ['STAIRS|OUTSIDE|FREE'], phone: ['DROPPED|IT|AGAIN?'], deli: ['PICKLES|OF THE|WEEK'], wine: ['TASTE|TONIGHT|AT SIX'], gift: ['CARDS|FOR|MOTHERS'], pet: ['DOGS|DRINK|FREE'] };
export const BOARDS_ES = ['HOY|POZOLE|ROJO', 'TACOS|TRES POR|DIEZ', 'PÁSELE|HAY|PAN DULCE', 'AGUA DE|JAMAICA|Y MANGO'];
/** Words for the small signs that hang over the pavement. */
export const BLADES: Record<string, string[]> = { cafe: ['COFFEE', 'CAFÉ', 'ESPRESSO'], restaurant: ['EAT', 'DINER', 'KITCHEN', 'LUNCH'], bar: ['BAR', 'COCKTAILS', 'BEER'], grocery: ['MARKET', 'DELI', 'WINE'], clothes: ['SHOES', 'VINTAGE', 'COATS'], beauty: ['BARBER', 'NAILS', 'HAIR'], laundry: ['WASH', 'LAUNDRY'], bakery: ['BREAD', 'BAKERY', 'PIE'], bank: ['ATM', 'BANK'], books: ['BOOKS'], general: ['OPEN', 'GIFTS', 'REPAIRS', 'KEYS'], pharmacy: ['DRUGS', 'RX'], hotel: ['HOTEL'], bike: ['BIKES'], flowers: ['FLOWERS'], lunch: ['LUNCH', 'SALADS', 'BURGERS', 'TO GO'], boba: ['BOBA', 'TEA'], coffee: ['COFFEE'], sweets: ['ICE CREAM', 'DONUTS'], super: ['MARKET'], gym: ['GYM', 'FITNESS'], phone: ['PHONES'], clinic: ['DENTIST', 'CLINIC'], optician: ['EYES', 'OPTICAL'], cannabis: ['OPEN'], post: ['SHIPPING', 'COPIES'], cowork: ['DESKS'], office: ['REALTY', 'TAXES', 'NOTARY'], gallery: ['ART', 'FRAMES'], pet: ['PETS'], hardware: ['HARDWARE', 'KEYS'], gift: ['GIFTS', 'CARDS'], home: ['LAMPS', 'RUGS'], jewelry: ['JEWELRY', 'WATCHES'], deli: ['CHEESE', 'DELI'], wine: ['WINE', 'LIQUOR'], cleaner: ['CLEANERS', 'TAILOR'], studio: ['DANCE', 'YOGA'], tattoo: ['TATTOO'], auto: ['GARAGE'] };
export const BLADES_ES: Record<string, string[]> = { restaurant: ['TACOS', 'PUPUSAS', 'COCINA'], cafe: ['CAFÉ'], grocery: ['FRUTAS', 'MERCADO'], bakery: ['PAN'], beauty: ['UÑAS', 'BARBERÍA'], bar: ['CANTINA'], general: ['ABIERTO'], laundry: ['LAVANDERÍA'] };

/** What is cooked in a real place, in the order of FOODS in pipeline/x_shops.py: line under the name, room behind the window. */
export const COOKS: [string, string?][] = [[''], ['Coffee'], ['Chinese', 'chinese'], ['Mexican', 'taqueria'], ['Sandwiches'], ['Pizza'], ['Japanese'], ['Burgers'], ['Italian'], ['American'], ['Bubble tea'], ['Sushi'], ['Vietnamese'], ['Thai'], ['Indian'], ['Seafood'], ['Mediterranean'], ['Korean'], ['Chicken'], ['Breakfast'], ['Ice cream'], ['Salads'], ['Juices'], ['French'], ['Noodles'], ['Donuts'], ['Barbecue'], ['Tea'], ['Ramen'], ['Hawaiian'], ['Filipino'], ['Bagels'], ['Peruvian'], ['Salvadoran', 'taqueria'], ['Steaks'], ['Desserts'], ['Wings'], ['Greek'], ['Pastries'], ['Brunch'], ['Pasta'], ['Curry'], ['Spanish'], ['Burmese'], ['Pakistani'], ['Dim sum', 'chinese'], ['Hot pot', 'chinese'], ['Latin American', 'taqueria'], ['Burritos', 'taqueria'], ['Nepalese'], ['Poke'], ['German'], ['Crepes'], ['Dumplings', 'chinese'], ['Middle Eastern'], ['Tapas'], ['Kebab'], ['Turkish'], ['Southern'], ['Brazilian'], ['Ethiopian'], ['Cantonese', 'chinese'], ['Moroccan'], ['Taiwanese', 'chinese'], ['Irish'], ['Persian'], ['Pho'], ['Tacos', 'taqueria'], ['Fish and chips'], ['Deli']];
/** Words for the small signs of real shops: only what is certain. By trade, after what the name itself says. */
const WORDS: Record<string, string> = { cafe: 'COFFEE', coffee: 'COFFEE', restaurant: 'RESTAURANT', lunch: 'FOOD', bar: 'BAR', grocery: 'MARKET', super: 'MARKET', clothes: 'CLOTHING', beauty: 'BEAUTY', laundry: 'LAUNDRY', bakery: 'BAKERY', bank: 'BANK', pharmacy: 'PHARMACY', hotel: 'HOTEL', bike: 'BICYCLES', flowers: 'FLOWERS', boba: 'TEA', sweets: 'SWEETS', gym: 'FITNESS', optician: 'OPTICAL', cannabis: 'DISPENSARY', cowork: 'OFFICES', gallery: 'ART', pet: 'PETS', hardware: 'HARDWARE', gift: 'GIFTS', home: 'HOME', jewelry: 'JEWELRY', deli: 'DELI', wine: 'LIQUOR', cleaner: 'CLEANERS', studio: 'STUDIO', auto: 'AUTO' },
  SAYS: [RegExp, string][] = [[/barb/i, 'BARBER'], [/nail/i, 'NAILS'], [/massage|reflex|\bspa\b/i, 'SPA'], [/hair|\bcuts?\b/i, 'HAIR'], [/shoe|sneaker|\bboots?\b/i, 'SHOES'], [/vintage|thrift/i, 'VINTAGE'], [/record|vinyl/i, 'RECORDS'], [/book|comic/i, 'BOOKS'], [/dental|dentist/i, 'DENTAL'], [/tattoo/i, 'TATTOO'], [/\bwines?\b/i, 'WINE'], [/pizz/i, 'PIZZA'], [/shoe repair/i, 'SHOES'], [/tailor/i, 'TAILOR']],
  /** The same in Chinatown, for what is certain. */ WORDS_ZH: Record<string, string> = { restaurant: '飯店', bakery: '餅家', laundry: '洗衣', bank: '銀行', books: '書局', pharmacy: '藥房', jewelry: '珠寶', gift: '禮品', hardware: '五金', cleaner: '乾洗', phone: '電訊', optician: '眼鏡' }, SAYS_ZH: [RegExp, string][] = [[/dim sum|tea house/i, '茶樓'], [/noodle|wonton|won ton/i, '麵家'], [/b\.?b\.?q|barbecue/i, '燒臘'], [/herb|ginseng/i, '藥材行'], [/jewel|jade/i, '珠寶'], [/hair/i, '髮廊'], [/barb/i, '理髮'], [/produce|vegetable/i, '菜市場']];
export const word = (name: string, trade: string, food: number) => { const c = COOKS[food]?.[0] ?? ''; return SAYS.find(([r]) => r.test(name))?.[1] ?? (c && c.length < 11 ? c.toUpperCase() : WORDS[trade] ?? 'OPEN'); }, wordZh = (name: string, trade: string) => SAYS_ZH.find(([r]) => r.test(name))?.[1] ?? WORDS_ZH[trade];
export const BOARDS_REAL = ['COME IN|OPEN|WELCOME', 'HELLO|OPEN|COME IN', 'WELCOME|OPEN|TODAY'];
/** A real name as our letters can write it. ok: is there such a letter? */
export function lettered(n: string, ok: (c: string) => boolean): string {
  if (/[a-z]/i.test(n)) n = n.replace(/[\u3040-\u9fff]+/g, ' '); n = n.replace(/^\$(\d+)/, '$1 Dollar').replace(/\$(?=[a-z])/gi, 's').replace(/(\d)\/(\d)/g, '$1-$2').replace(/ ?\/ /g, ' & ').replace(/\//g, '-').replace(/# ?(\d)/g, 'No. $1').replace(/@/g, 'at').replace(/["!^*]/g, '').replace(/\s+/g, ' ').trim();
  const s = [...n].map(c => c === ' ' || ok(c) ? c : c.normalize('NFD').replace(/[\u0300-\u036f]/g, '')).filter(c => c === ' ' || [...c].every(ok)).join('').trim(); return s.length > 1 ? s : '';
}
