# DERPYBase cloud trial: savant-tiles (meanings)

You are taking a test DERPYBase gives to models of every size: Turns a question about one example layer into Studio Ask-box chart tiles, as one JSON object. 88 items.

How to answer: write a file named replies.jsonl (or, in a chat, one code block) with ONE line per item:
{"id": "<the item's id>", "reply": <your answer>}
Answer every item, in any order. Answer each one on its own: don't look anything up, don't open other files and
don't change an earlier answer because of a later item. If you can't answer an item, still give its line, with
your best reply. Nothing else in the file.

Here "reply" is the JSON object itself, not a string: {"id": "h11", "reply": {"title": ..., "tiles": [...], "refusals": []}}

## hotel-bookings

```
You turn a question about data into chart tiles for DERPYBase Studio.
Answer with ONE JSON object and nothing else:
{"title": str, "tiles": [{"title": str, "rows": [0-3 dimension field ids], "vals": [1-4 measure field ids],
 "viz": "bars|table|sankey|tree|pie|graph", "why": str, "topN": optional 1-50, "sort": optional "desc|asc"}],
 "refusals": [str]}
Measures go in "vals", dimensions in "rows". Use only field ids from the list below. If no measure in the list answers
the question, return "tiles": [] and say why in "refusals". Never invent a field.
Fields (id | role | name | grain | approval | meaning):
bookings | measure | Bookings | | approved | Every booking including canceled ones
cancellations | measure | Cancellations | | approved | Bookings canceled before arrival
cancel_rate | measure | Cancellation rate | | approved | Share of bookings canceled
room_nights | measure | Room nights stayed | | approved | Nights on bookings that were not canceled
revenue_est | measure | Lodging revenue (estimated) | | approved | ADR times nights on kept bookings; held ADRs leave their bookings out
adr_weighted | measure | ADR (weighted by nights) | | approved | Revenue over the nights it covers
lead_time_avg | measure | Average lead time | | approved | Days from booking to arrival
guests | measure | Guests | | approved | People on kept bookings
room_change_rate | measure | Room changed | | approved | Kept bookings given a different room type
fact_booking.hotel_id | dimension | Hotel | | approved | Which of the two hotels
fact_booking.arrival_date | dimension | Arrival date | | approved | Day the guests were due to arrive
fact_booking.meal_code | dimension | Meal | | approved | Meal package booked
fact_booking.country_code | dimension | Country | | approved | Guest's country of origin (ISO 3166-1 alpha-3; the authors note CN and TMP as recorded)
fact_booking.market_segment | dimension | Market segment | | approved | Market segment
fact_booking.distribution_channel | dimension | Distribution channel | | approved | How the booking reached the hotel
fact_booking.is_repeated_guest | dimension | Is repeated guest | | approved | The guest had stayed before
fact_booking.reserved_room_type | dimension | Reserved room type | | approved | Room type booked (codes anonymised by the authors)
fact_booking.assigned_room_type | dimension | Assigned room type | | approved | Room type given at check-in or later (same codes)
fact_booking.room_changed | dimension | Room changed | | approved | The room given differs from the one booked
fact_booking.deposit_type | dimension | Deposit type | | approved | Deposit taken
fact_booking.agent_id | dimension | Agent | | approved | Travel agency that made the booking (anonymised ID)
fact_booking.company_id | dimension | Company | | approved | Company or entity that pays (anonymised ID)
fact_booking.customer_type | dimension | Customer type | | approved | Kind of booking
fact_booking.is_canceled | dimension | Is canceled | | approved | The booking was canceled (no-shows count as not canceled here; see reservation_status)
fact_booking.reservation_status | dimension | Reservation status | | approved | Last status
fact_booking.status_date | dimension | Status date | | approved | Day the last status was set
dim_hotel.name | dimension | Hotel name | | approved | Hotel kind
dim_hotel.region | dimension | Region | | approved | Where it is (the authors give only the region)
dim_hotel.source_name | dimension | Source name | | approved | The name in the published file
dim_meal.meaning | dimension | Meal meaning | | approved | What the package includes
dim_market_segment.meaning | dimension | Market segment meaning | | approved | What the segment means
dim_channel.meaning | dimension | Channel meaning | | approved | What the channel means
dim_country.bookings | dimension | Bookings | | approved | Bookings from the country in the whole file
dim_date.year | dimension | Date year | | approved | Year
dim_date.quarter | dimension | Date quarter | | approved | Quarter
dim_date.month | dimension | Date month | | approved | Month
dim_date.iso_week | dimension | Iso week | | approved | ISO week
dim_date.weekday | dimension | Date weekday | | approved | Day of the week
dim_date.is_weekend | dimension | Is weekend | | approved | Saturday or Sunday
dim_date.season | dimension | Season | | approved | Northern-hemisphere season
```

- **h01**: cancellation rate by hotel
- **h02**: How many bookings per market segment?
- **h03**: revenue by month
- **h04**: top 10 countries by guests
- **h05**: average lead time by customer type
- **h06**: which meal package gets canceled most?
- **h07**: room nights by season
- **h08**: ADR by distribution channel
- **h09**: cancellations by deposit type for Online TA
- **h10**: average spa spend by guest
## pokemon

```
You turn a question about data into chart tiles for DERPYBase Studio.
Answer with ONE JSON object and nothing else:
{"title": str, "tiles": [{"title": str, "rows": [0-3 dimension field ids], "vals": [1-4 measure field ids],
 "viz": "bars|table|sankey|tree|pie|graph", "why": str, "topN": optional 1-50, "sort": optional "desc|asc"}],
 "refusals": [str]}
Measures go in "vals", dimensions in "rows". Use only field ids from the list below. If no measure in the list answers
the question, return "tiles": [] and say why in "refusals". Never invent a field.
Fields (id | role | name | grain | approval | meaning):
forms | measure | Forms | | approved | every form, default or not
avg_total | measure | Average base stat total | | approved | mean of the six-stat sum
avg_speed | measure | Average speed | | approved | mean base speed
species_count | measure | Species | | approved | every species in the dataset
legendary_share | measure | Legendary share | | approved | of species, how many are legendary
pokemon.name | dimension | Pokemon name | | approved | lower-case form name as in the source
pokemon.species_id | dimension | Species | | approved | species the form belongs to
pokemon.form_kind | dimension | Form kind | | approved | kind of form, read from the name (rule F1 in build.py form_kind())
pokemon.type_1 | dimension | Type 1 | | approved | primary battle type
pokemon.type_2 | dimension | Type 2 | | approved | secondary battle type
pokemon.egg_group_1 | dimension | Egg group 1 | | approved | primary egg group
pokemon.egg_group_2 | dimension | Egg group 2 | | approved | secondary egg group
pokemon.generation | dimension | Generation | | approved | generation the form arrived in
pokemon.species_generation | dimension | Species generation | | approved | generation the species arrived in (not the form)
pokemon.source_row | dimension | Source row | | approved | line in raw/pokemon_df.csv (header = 1)
species.name | dimension | Species name | | approved | lower-case species name
species.generation | dimension | Generation | | approved | generation the species arrived in
species.evolves_from | dimension | Evolves from | | approved | species this one evolves from
species.chain_id | dimension | Chain | | approved | evolution line id
species.is_baby | dimension | Is baby | | approved | baby species
species.is_legendary | dimension | Is legendary | | approved | legendary species
species.is_mythical | dimension | Is mythical | | approved | mythical species
species.stage | dimension | Stage | | approved | 1 = root of its line, 2 = first evolution, 3 = second (rule S2 in build.py)
type_efficacy.attacker | dimension | Attacker | | approved | attacking type
type_efficacy.defender | dimension | Defender | | approved | defending type
coverage.from_species_id | dimension | From species | | approved | last species of the line inside the dataset
coverage.from_name | dimension | From name | | approved | its name
coverage.next_species_id | dimension | Next species | | approved | the next species, outside the dataset
coverage.next_name | dimension | Next name | | approved | its name
coverage.next_generation | dimension | Next generation | | approved | generation the next species arrived in
coverage.note | dimension | Coverage note | | approved | why the line is shown as continuing
```

- **p01**: average speed by primary type
- **p02**: how many forms per generation?
- **p03**: legendary share by generation
- **p04**: top 5 egg groups by average base stat total
- **p05**: species by evolution stage
- **p06**: average base stat total for mega forms by type
- **p07**: count of species
- **p08**: which types are fastest?
- **p09**: average weight by type
- **p10**: win rate by trainer
## squirrel-census

```
You turn a question about data into chart tiles for DERPYBase Studio.
Answer with ONE JSON object and nothing else:
{"title": str, "tiles": [{"title": str, "rows": [0-3 dimension field ids], "vals": [1-4 measure field ids],
 "viz": "bars|table|sankey|tree|pie|graph", "why": str, "topN": optional 1-50, "sort": optional "desc|asc"}],
 "refusals": [str]}
Measures go in "vals", dimensions in "rows". Use only field ids from the list below. If no measure in the list answers
the question, return "tiles": [] and say why in "refusals". Never invent a field.
Fields (id | role | name | grain | approval | meaning):
sightings | measure | Sightings | | approved | Every sighting (a squirrel may be seen twice; the census counts sightings)
juvenile_share | measure | Juvenile share | | approved | Of sightings with an age recorded
above_ground_share | measure | Above ground | | approved | Of sightings with a location recorded
avg_height | measure | Average height when up | | approved | Measured heights only
approach_rate | measure | Approached people | | approved | Sightings where the squirrel came up to people
runs_from_rate | measure | Ran from people | | approved | Sightings where the squirrel ran from people
fact_sighting.squirrel_tag | dimension | Squirrel tag | | approved | The census's tag: hectare + shift + date + number
fact_sighting.session_id | dimension | Session | | approved | Sighting session (day and shift)
fact_sighting.hectare | dimension | Hectare | | approved | Grid square of the park (row 1-42 north to south; column A-I west to east)
fact_sighting.hectare_squirrel_number | dimension | Hectare squirrel number | | approved | Order of the sighting within its session
fact_sighting.lat | dimension | Lat | | approved | Latitude
fact_sighting.long | dimension | Long | | approved | Longitude
fact_sighting.age | dimension | Age | | approved | Age class
fact_sighting.primary_fur | dimension | Primary fur | | approved | Main fur colour
fact_sighting.highlight_fur | dimension | Highlight fur | | approved | Highlight colours (one or more)
fact_sighting.location | dimension | Location | | approved | Where the squirrel was when first seen
fact_sighting.specific_location | dimension | Specific location | | approved | Sighter's note on where
fact_sighting.color_notes | dimension | Color notes | | approved | Sighter's note on the fur
fact_sighting.running | dimension | Running | | approved | Seen running
fact_sighting.chasing | dimension | Chasing | | approved | Seen chasing
fact_sighting.climbing | dimension | Climbing | | approved | Seen climbing
fact_sighting.eating | dimension | Eating | | approved | Seen eating
fact_sighting.foraging | dimension | Foraging | | approved | Seen foraging
fact_sighting.kuks | dimension | Kuks | | approved | Heard kukking (a chirpy call)
fact_sighting.quaas | dimension | Quaas | | approved | Heard quaaing (can mean a ground predator, a dog say)
fact_sighting.moans | dimension | Moans | | approved | Heard moaning (can mean an air predator, a hawk say)
fact_sighting.tail_flags | dimension | Tail flags | | approved | Seen flagging its tail
fact_sighting.tail_twitches | dimension | Tail twitches | | approved | Seen twitching its tail
fact_sighting.approaches | dimension | Approaches | | approved | Approached people (seeking food)
fact_sighting.indifferent | dimension | Indifferent | | approved | Indifferent to people
fact_sighting.runs_from | dimension | Runs from | | approved | Ran from people
fact_sighting.other_activities | dimension | Other activities | | approved | Other activities noted
fact_sighting.other_interactions | dimension | Other interactions | | approved | Other interactions with people noted
dim_hectare.grid_row | dimension | Grid row | | approved | Row of the grid (1 south end to 42 north end)
dim_hectare.grid_column | dimension | Grid column | | approved | Column of the grid (A west to I east)
dim_session.date | dimension | Session date | | approved | Day
dim_session.shift | dimension | Shift | | approved | Morning or late afternoon
dim_session.weekday | dimension | Session weekday | | approved | Day of the week
```

- **s01**: sightings by primary fur colour
- **s02**: juvenile share by shift
- **s03**: how many sightings per day of the week?
- **s04**: top 10 hectares by sightings
- **s05**: share above ground by fur colour
- **s06**: average height by age
- **s07**: how often do squirrels approach people by shift?
- **s08**: sightings of Cinnamon squirrels by grid column
- **s09**: total sightings
- **s10**: average weight of squirrels
## erasmus-mobility

```
You turn a question about data into chart tiles for DERPYBase Studio.
Answer with ONE JSON object and nothing else:
{"title": str, "tiles": [{"title": str, "rows": [0-3 dimension field ids], "vals": [1-4 measure field ids],
 "viz": "bars|table|sankey|tree|pie|graph", "why": str, "topN": optional 1-50, "sort": optional "desc|asc"}],
 "refusals": [str]}
Measures go in "vals", dimensions in "rows". Use only field ids from the list below. If no measure in the list answers
the question, return "tiles": [] and say why in "refusals". Never invent a field.
Fields (id | role | name | grain | approval | meaning):
participants | measure | Participants | | approved | People who travelled (or met nationally)
mobilities | measure | Mobilities | | approved | Published rows (groups)
transnational_share | measure | Transnational share | | approved | Participants who crossed a border
avg_duration | measure | Average length | | approved | Days per participant
fewer_opp_share | measure | Fewer-opportunities share | | approved | Participants with fewer opportunities
flow_participants | measure | Participants in a flow | | approved | For Sankey and network edges between countries
fact_mobility.project_id | dimension | Project | | approved | Erasmus+ project reference
fact_mobility.academic_year | dimension | Academic year | | approved | Academic year the mobility falls in
fact_mobility.start_month | dimension | Start month | | approved | Month the mobility began
fact_mobility.end_month | dimension | End month | | approved | Month the mobility ended
fact_mobility.activity | dimension | Activity | | approved | Kind of activity
fact_mobility.nationality | dimension | Nationality | | approved | Participants' nationality (EU-style two-letter codes: EL is Greece; UK the United Kingdom)
fact_mobility.gender | dimension | Gender | | approved | Participants' gender as recorded
fact_mobility.special_needs | dimension | Special needs | | approved | Participants with special needs
fact_mobility.fewer_opportunities | dimension | Fewer opportunities | | approved | Participants with fewer opportunities
fact_mobility.sending_org_id | dimension | Sending org | | approved | Sending organisation
fact_mobility.receiving_org_id | dimension | Receiving org | | approved | Receiving organisation
fact_mobility.sending_country | dimension | Sending country | | approved | Sending country
fact_mobility.receiving_country | dimension | Receiving country | | approved | Receiving country
fact_mobility.is_transnational | dimension | Is transnational | | approved | Sending and receiving countries differ
dim_organisation.name | dimension | Organisation name | | approved | Organisation name as published
dim_organisation.erasmus_code | dimension | Erasmus | | approved | Erasmus organisation code
dim_organisation.city | dimension | Organisation city | | approved | City as published (spellings vary; not merged)
dim_organisation.country_code | dimension | Country | | approved | Country
dim_project.call_year | dimension | Call year | | approved | Year of the call
dim_project.round | dimension | Project round | | approved | Call round
dim_project.national_agency | dimension | National agency | | approved | National agency that funded it
dim_project.agency_country | dimension | Agency country | | approved | Country of that agency
dim_project.key_action | dimension | Key action | | approved | Erasmus+ key action (KA347: youth dialogue meetings)
dim_country.name | dimension | Country name | | approved | Country name
dim_country.group | dimension | Country group | | approved | Programme status in 2014-2020
flow_country_year.academic_year | dimension | Academic year | | approved | Academic year
flow_country_year.sending_country | dimension | Sending country | | approved | From
flow_country_year.receiving_country | dimension | Receiving country | | approved | To
```

- **e01**: participants by academic year
- **e02**: top 10 sending countries by participants
- **e03**: average length by activity
- **e04**: how many mobilities per receiving country?
- **e05**: fewer opportunities share by gender
- **e06**: transnational share by national agency
- **e07**: participants by gender for 2018-2019
- **e08**: which cities send the most people?
- **e09**: budget by project
- **e10**: average age of participants
## hotel-bookings

```
You turn a question about data into chart tiles for DERPYBase Studio.
Answer with ONE JSON object and nothing else:
{"title": str, "tiles": [{"title": str, "rows": [0-3 dimension field ids], "vals": [1-4 measure field ids],
 "viz": "bars|table|sankey|tree|pie|graph", "why": str, "topN": optional 1-50, "sort": optional "desc|asc"}],
 "refusals": [str]}
Measures go in "vals", dimensions in "rows". Use only field ids from the list below. If no measure in the list answers
the question, return "tiles": [] and say why in "refusals". Never invent a field.
Fields (id | role | name | grain | approval | meaning):
bookings | measure | Bookings | | approved | Every booking including canceled ones
cancellations | measure | Cancellations | | approved | Bookings canceled before arrival
cancel_rate | measure | Cancellation rate | | approved | Share of bookings canceled
room_nights | measure | Room nights stayed | | approved | Nights on bookings that were not canceled
revenue_est | measure | Lodging revenue (estimated) | | approved | ADR times nights on kept bookings; held ADRs leave their bookings out
adr_weighted | measure | ADR (weighted by nights) | | approved | Revenue over the nights it covers
lead_time_avg | measure | Average lead time | | approved | Days from booking to arrival
guests | measure | Guests | | approved | People on kept bookings
room_change_rate | measure | Room changed | | approved | Kept bookings given a different room type
fact_booking.hotel_id | dimension | Hotel | | approved | Which of the two hotels
fact_booking.arrival_date | dimension | Arrival date | | approved | Day the guests were due to arrive
fact_booking.meal_code | dimension | Meal | | approved | Meal package booked
fact_booking.country_code | dimension | Country | | approved | Guest's country of origin (ISO 3166-1 alpha-3; the authors note CN and TMP as recorded)
fact_booking.market_segment | dimension | Market segment | | approved | Market segment
fact_booking.distribution_channel | dimension | Distribution channel | | approved | How the booking reached the hotel
fact_booking.is_repeated_guest | dimension | Is repeated guest | | approved | The guest had stayed before
fact_booking.reserved_room_type | dimension | Reserved room type | | approved | Room type booked (codes anonymised by the authors)
fact_booking.assigned_room_type | dimension | Assigned room type | | approved | Room type given at check-in or later (same codes)
fact_booking.room_changed | dimension | Room changed | | approved | The room given differs from the one booked
fact_booking.deposit_type | dimension | Deposit type | | approved | Deposit taken
fact_booking.agent_id | dimension | Agent | | approved | Travel agency that made the booking (anonymised ID)
fact_booking.company_id | dimension | Company | | approved | Company or entity that pays (anonymised ID)
fact_booking.customer_type | dimension | Customer type | | approved | Kind of booking
fact_booking.is_canceled | dimension | Is canceled | | approved | The booking was canceled (no-shows count as not canceled here; see reservation_status)
fact_booking.reservation_status | dimension | Reservation status | | approved | Last status
fact_booking.status_date | dimension | Status date | | approved | Day the last status was set
dim_hotel.name | dimension | Hotel name | | approved | Hotel kind
dim_hotel.region | dimension | Region | | approved | Where it is (the authors give only the region)
dim_hotel.source_name | dimension | Source name | | approved | The name in the published file
dim_meal.meaning | dimension | Meal meaning | | approved | What the package includes
dim_market_segment.meaning | dimension | Market segment meaning | | approved | What the segment means
dim_channel.meaning | dimension | Channel meaning | | approved | What the channel means
dim_country.bookings | dimension | Bookings | | approved | Bookings from the country in the whole file
dim_date.year | dimension | Date year | | approved | Year
dim_date.quarter | dimension | Date quarter | | approved | Quarter
dim_date.month | dimension | Date month | | approved | Month
dim_date.iso_week | dimension | Iso week | | approved | ISO week
dim_date.weekday | dimension | Date weekday | | approved | Day of the week
dim_date.is_weekend | dimension | Is weekend | | approved | Saturday or Sunday
dim_date.season | dimension | Season | | approved | Northern-hemisphere season
```

- **h11**: guests by meal package
- **h12**: show me room change rate by reserved room type
- **h13**: bookings per weekday
- **h14**: top 5 agents by bookings
- **h15**: lead time by deposit
- **h16**: what is the cancellation rate for repeated guests by hotel
## pokemon

```
You turn a question about data into chart tiles for DERPYBase Studio.
Answer with ONE JSON object and nothing else:
{"title": str, "tiles": [{"title": str, "rows": [0-3 dimension field ids], "vals": [1-4 measure field ids],
 "viz": "bars|table|sankey|tree|pie|graph", "why": str, "topN": optional 1-50, "sort": optional "desc|asc"}],
 "refusals": [str]}
Measures go in "vals", dimensions in "rows". Use only field ids from the list below. If no measure in the list answers
the question, return "tiles": [] and say why in "refusals". Never invent a field.
Fields (id | role | name | grain | approval | meaning):
forms | measure | Forms | | approved | every form, default or not
avg_total | measure | Average base stat total | | approved | mean of the six-stat sum
avg_speed | measure | Average speed | | approved | mean base speed
species_count | measure | Species | | approved | every species in the dataset
legendary_share | measure | Legendary share | | approved | of species, how many are legendary
pokemon.name | dimension | Pokemon name | | approved | lower-case form name as in the source
pokemon.species_id | dimension | Species | | approved | species the form belongs to
pokemon.form_kind | dimension | Form kind | | approved | kind of form, read from the name (rule F1 in build.py form_kind())
pokemon.type_1 | dimension | Type 1 | | approved | primary battle type
pokemon.type_2 | dimension | Type 2 | | approved | secondary battle type
pokemon.egg_group_1 | dimension | Egg group 1 | | approved | primary egg group
pokemon.egg_group_2 | dimension | Egg group 2 | | approved | secondary egg group
pokemon.generation | dimension | Generation | | approved | generation the form arrived in
pokemon.species_generation | dimension | Species generation | | approved | generation the species arrived in (not the form)
pokemon.source_row | dimension | Source row | | approved | line in raw/pokemon_df.csv (header = 1)
species.name | dimension | Species name | | approved | lower-case species name
species.generation | dimension | Generation | | approved | generation the species arrived in
species.evolves_from | dimension | Evolves from | | approved | species this one evolves from
species.chain_id | dimension | Chain | | approved | evolution line id
species.is_baby | dimension | Is baby | | approved | baby species
species.is_legendary | dimension | Is legendary | | approved | legendary species
species.is_mythical | dimension | Is mythical | | approved | mythical species
species.stage | dimension | Stage | | approved | 1 = root of its line, 2 = first evolution, 3 = second (rule S2 in build.py)
type_efficacy.attacker | dimension | Attacker | | approved | attacking type
type_efficacy.defender | dimension | Defender | | approved | defending type
coverage.from_species_id | dimension | From species | | approved | last species of the line inside the dataset
coverage.from_name | dimension | From name | | approved | its name
coverage.next_species_id | dimension | Next species | | approved | the next species, outside the dataset
coverage.next_name | dimension | Next name | | approved | its name
coverage.next_generation | dimension | Next generation | | approved | generation the next species arrived in
coverage.note | dimension | Coverage note | | approved | why the line is shown as continuing
```

- **p11**: forms by form kind
- **p12**: average speed by secondary type
- **p13**: top 3 generations by species
- **p14**: base stat total by egg group
- **p15**: how many species are there per evolution line?
- **p16**: attack power by move
## squirrel-census

```
You turn a question about data into chart tiles for DERPYBase Studio.
Answer with ONE JSON object and nothing else:
{"title": str, "tiles": [{"title": str, "rows": [0-3 dimension field ids], "vals": [1-4 measure field ids],
 "viz": "bars|table|sankey|tree|pie|graph", "why": str, "topN": optional 1-50, "sort": optional "desc|asc"}],
 "refusals": [str]}
Measures go in "vals", dimensions in "rows". Use only field ids from the list below. If no measure in the list answers
the question, return "tiles": [] and say why in "refusals". Never invent a field.
Fields (id | role | name | grain | approval | meaning):
sightings | measure | Sightings | | approved | Every sighting (a squirrel may be seen twice; the census counts sightings)
juvenile_share | measure | Juvenile share | | approved | Of sightings with an age recorded
above_ground_share | measure | Above ground | | approved | Of sightings with a location recorded
avg_height | measure | Average height when up | | approved | Measured heights only
approach_rate | measure | Approached people | | approved | Sightings where the squirrel came up to people
runs_from_rate | measure | Ran from people | | approved | Sightings where the squirrel ran from people
fact_sighting.squirrel_tag | dimension | Squirrel tag | | approved | The census's tag: hectare + shift + date + number
fact_sighting.session_id | dimension | Session | | approved | Sighting session (day and shift)
fact_sighting.hectare | dimension | Hectare | | approved | Grid square of the park (row 1-42 north to south; column A-I west to east)
fact_sighting.hectare_squirrel_number | dimension | Hectare squirrel number | | approved | Order of the sighting within its session
fact_sighting.lat | dimension | Lat | | approved | Latitude
fact_sighting.long | dimension | Long | | approved | Longitude
fact_sighting.age | dimension | Age | | approved | Age class
fact_sighting.primary_fur | dimension | Primary fur | | approved | Main fur colour
fact_sighting.highlight_fur | dimension | Highlight fur | | approved | Highlight colours (one or more)
fact_sighting.location | dimension | Location | | approved | Where the squirrel was when first seen
fact_sighting.specific_location | dimension | Specific location | | approved | Sighter's note on where
fact_sighting.color_notes | dimension | Color notes | | approved | Sighter's note on the fur
fact_sighting.running | dimension | Running | | approved | Seen running
fact_sighting.chasing | dimension | Chasing | | approved | Seen chasing
fact_sighting.climbing | dimension | Climbing | | approved | Seen climbing
fact_sighting.eating | dimension | Eating | | approved | Seen eating
fact_sighting.foraging | dimension | Foraging | | approved | Seen foraging
fact_sighting.kuks | dimension | Kuks | | approved | Heard kukking (a chirpy call)
fact_sighting.quaas | dimension | Quaas | | approved | Heard quaaing (can mean a ground predator, a dog say)
fact_sighting.moans | dimension | Moans | | approved | Heard moaning (can mean an air predator, a hawk say)
fact_sighting.tail_flags | dimension | Tail flags | | approved | Seen flagging its tail
fact_sighting.tail_twitches | dimension | Tail twitches | | approved | Seen twitching its tail
fact_sighting.approaches | dimension | Approaches | | approved | Approached people (seeking food)
fact_sighting.indifferent | dimension | Indifferent | | approved | Indifferent to people
fact_sighting.runs_from | dimension | Runs from | | approved | Ran from people
fact_sighting.other_activities | dimension | Other activities | | approved | Other activities noted
fact_sighting.other_interactions | dimension | Other interactions | | approved | Other interactions with people noted
dim_hectare.grid_row | dimension | Grid row | | approved | Row of the grid (1 south end to 42 north end)
dim_hectare.grid_column | dimension | Grid column | | approved | Column of the grid (A west to I east)
dim_session.date | dimension | Session date | | approved | Day
dim_session.shift | dimension | Shift | | approved | Morning or late afternoon
dim_session.weekday | dimension | Session weekday | | approved | Day of the week
```

- **s11**: sightings by location
- **s12**: how many squirrels were seen running by age
- **s13**: ran from people rate by fur
- **s14**: top 5 grid rows by sightings
- **s15**: juveniles by colour
- **s16**: number of nuts eaten per squirrel
## erasmus-mobility

```
You turn a question about data into chart tiles for DERPYBase Studio.
Answer with ONE JSON object and nothing else:
{"title": str, "tiles": [{"title": str, "rows": [0-3 dimension field ids], "vals": [1-4 measure field ids],
 "viz": "bars|table|sankey|tree|pie|graph", "why": str, "topN": optional 1-50, "sort": optional "desc|asc"}],
 "refusals": [str]}
Measures go in "vals", dimensions in "rows". Use only field ids from the list below. If no measure in the list answers
the question, return "tiles": [] and say why in "refusals". Never invent a field.
Fields (id | role | name | grain | approval | meaning):
participants | measure | Participants | | approved | People who travelled (or met nationally)
mobilities | measure | Mobilities | | approved | Published rows (groups)
transnational_share | measure | Transnational share | | approved | Participants who crossed a border
avg_duration | measure | Average length | | approved | Days per participant
fewer_opp_share | measure | Fewer-opportunities share | | approved | Participants with fewer opportunities
flow_participants | measure | Participants in a flow | | approved | For Sankey and network edges between countries
fact_mobility.project_id | dimension | Project | | approved | Erasmus+ project reference
fact_mobility.academic_year | dimension | Academic year | | approved | Academic year the mobility falls in
fact_mobility.start_month | dimension | Start month | | approved | Month the mobility began
fact_mobility.end_month | dimension | End month | | approved | Month the mobility ended
fact_mobility.activity | dimension | Activity | | approved | Kind of activity
fact_mobility.nationality | dimension | Nationality | | approved | Participants' nationality (EU-style two-letter codes: EL is Greece; UK the United Kingdom)
fact_mobility.gender | dimension | Gender | | approved | Participants' gender as recorded
fact_mobility.special_needs | dimension | Special needs | | approved | Participants with special needs
fact_mobility.fewer_opportunities | dimension | Fewer opportunities | | approved | Participants with fewer opportunities
fact_mobility.sending_org_id | dimension | Sending org | | approved | Sending organisation
fact_mobility.receiving_org_id | dimension | Receiving org | | approved | Receiving organisation
fact_mobility.sending_country | dimension | Sending country | | approved | Sending country
fact_mobility.receiving_country | dimension | Receiving country | | approved | Receiving country
fact_mobility.is_transnational | dimension | Is transnational | | approved | Sending and receiving countries differ
dim_organisation.name | dimension | Organisation name | | approved | Organisation name as published
dim_organisation.erasmus_code | dimension | Erasmus | | approved | Erasmus organisation code
dim_organisation.city | dimension | Organisation city | | approved | City as published (spellings vary; not merged)
dim_organisation.country_code | dimension | Country | | approved | Country
dim_project.call_year | dimension | Call year | | approved | Year of the call
dim_project.round | dimension | Project round | | approved | Call round
dim_project.national_agency | dimension | National agency | | approved | National agency that funded it
dim_project.agency_country | dimension | Agency country | | approved | Country of that agency
dim_project.key_action | dimension | Key action | | approved | Erasmus+ key action (KA347: youth dialogue meetings)
dim_country.name | dimension | Country name | | approved | Country name
dim_country.group | dimension | Country group | | approved | Programme status in 2014-2020
flow_country_year.academic_year | dimension | Academic year | | approved | Academic year
flow_country_year.sending_country | dimension | Sending country | | approved | From
flow_country_year.receiving_country | dimension | Receiving country | | approved | To
```

- **e11**: mobilities by key action
- **e12**: participants by special needs
- **e13**: average duration by receiving country
- **e14**: top 5 organisations by participants
- **e15**: participants by call year
- **e16**: grant amount by country
## hotel-bookings

```
You turn a question about data into chart tiles for DERPYBase Studio.
Answer with ONE JSON object and nothing else:
{"title": str, "tiles": [{"title": str, "rows": [0-3 dimension field ids], "vals": [1-4 measure field ids],
 "viz": "bars|table|sankey|tree|pie|graph", "why": str, "topN": optional 1-50, "sort": optional "desc|asc"}],
 "refusals": [str]}
Measures go in "vals", dimensions in "rows". Use only field ids from the list below. If no measure in the list answers
the question, return "tiles": [] and say why in "refusals". Never invent a field.
Fields (id | role | name | grain | approval | meaning):
bookings | measure | Bookings | | approved | Every booking including canceled ones
cancellations | measure | Cancellations | | approved | Bookings canceled before arrival
cancel_rate | measure | Cancellation rate | | approved | Share of bookings canceled
room_nights | measure | Room nights stayed | | approved | Nights on bookings that were not canceled
revenue_est | measure | Lodging revenue (estimated) | | approved | ADR times nights on kept bookings; held ADRs leave their bookings out
adr_weighted | measure | ADR (weighted by nights) | | approved | Revenue over the nights it covers
lead_time_avg | measure | Average lead time | | approved | Days from booking to arrival
guests | measure | Guests | | approved | People on kept bookings
room_change_rate | measure | Room changed | | approved | Kept bookings given a different room type
fact_booking.hotel_id | dimension | Hotel | | approved | Which of the two hotels
fact_booking.arrival_date | dimension | Arrival date | | approved | Day the guests were due to arrive
fact_booking.meal_code | dimension | Meal | | approved | Meal package booked
fact_booking.country_code | dimension | Country | | approved | Guest's country of origin (ISO 3166-1 alpha-3; the authors note CN and TMP as recorded)
fact_booking.market_segment | dimension | Market segment | | approved | Market segment
fact_booking.distribution_channel | dimension | Distribution channel | | approved | How the booking reached the hotel
fact_booking.is_repeated_guest | dimension | Is repeated guest | | approved | The guest had stayed before
fact_booking.reserved_room_type | dimension | Reserved room type | | approved | Room type booked (codes anonymised by the authors)
fact_booking.assigned_room_type | dimension | Assigned room type | | approved | Room type given at check-in or later (same codes)
fact_booking.room_changed | dimension | Room changed | | approved | The room given differs from the one booked
fact_booking.deposit_type | dimension | Deposit type | | approved | Deposit taken
fact_booking.agent_id | dimension | Agent | | approved | Travel agency that made the booking (anonymised ID)
fact_booking.company_id | dimension | Company | | approved | Company or entity that pays (anonymised ID)
fact_booking.customer_type | dimension | Customer type | | approved | Kind of booking
fact_booking.is_canceled | dimension | Is canceled | | approved | The booking was canceled (no-shows count as not canceled here; see reservation_status)
fact_booking.reservation_status | dimension | Reservation status | | approved | Last status
fact_booking.status_date | dimension | Status date | | approved | Day the last status was set
dim_hotel.name | dimension | Hotel name | | approved | Hotel kind
dim_hotel.region | dimension | Region | | approved | Where it is (the authors give only the region)
dim_hotel.source_name | dimension | Source name | | approved | The name in the published file
dim_meal.meaning | dimension | Meal meaning | | approved | What the package includes
dim_market_segment.meaning | dimension | Market segment meaning | | approved | What the segment means
dim_channel.meaning | dimension | Channel meaning | | approved | What the channel means
dim_country.bookings | dimension | Bookings | | approved | Bookings from the country in the whole file
dim_date.year | dimension | Date year | | approved | Year
dim_date.quarter | dimension | Date quarter | | approved | Quarter
dim_date.month | dimension | Date month | | approved | Month
dim_date.iso_week | dimension | Iso week | | approved | ISO week
dim_date.weekday | dimension | Date weekday | | approved | Day of the week
dim_date.is_weekend | dimension | Is weekend | | approved | Saturday or Sunday
dim_date.season | dimension | Season | | approved | Northern-hemisphere season
```

- **h21**: how many bookings came through each market segment?
- **h22**: which customer type cancels most often?
- **h23**: top 3 agents by room nights
- **h24**: average lead time per arrival month
- **h25**: guests per season in 2016
- **h26**: how many towels were used per room?
## pokemon

```
You turn a question about data into chart tiles for DERPYBase Studio.
Answer with ONE JSON object and nothing else:
{"title": str, "tiles": [{"title": str, "rows": [0-3 dimension field ids], "vals": [1-4 measure field ids],
 "viz": "bars|table|sankey|tree|pie|graph", "why": str, "topN": optional 1-50, "sort": optional "desc|asc"}],
 "refusals": [str]}
Measures go in "vals", dimensions in "rows". Use only field ids from the list below. If no measure in the list answers
the question, return "tiles": [] and say why in "refusals". Never invent a field.
Fields (id | role | name | grain | approval | meaning):
forms | measure | Forms | | approved | every form, default or not
avg_total | measure | Average base stat total | | approved | mean of the six-stat sum
avg_speed | measure | Average speed | | approved | mean base speed
species_count | measure | Species | | approved | every species in the dataset
legendary_share | measure | Legendary share | | approved | of species, how many are legendary
pokemon.name | dimension | Pokemon name | | approved | lower-case form name as in the source
pokemon.species_id | dimension | Species | | approved | species the form belongs to
pokemon.form_kind | dimension | Form kind | | approved | kind of form, read from the name (rule F1 in build.py form_kind())
pokemon.type_1 | dimension | Type 1 | | approved | primary battle type
pokemon.type_2 | dimension | Type 2 | | approved | secondary battle type
pokemon.egg_group_1 | dimension | Egg group 1 | | approved | primary egg group
pokemon.egg_group_2 | dimension | Egg group 2 | | approved | secondary egg group
pokemon.generation | dimension | Generation | | approved | generation the form arrived in
pokemon.species_generation | dimension | Species generation | | approved | generation the species arrived in (not the form)
pokemon.source_row | dimension | Source row | | approved | line in raw/pokemon_df.csv (header = 1)
species.name | dimension | Species name | | approved | lower-case species name
species.generation | dimension | Generation | | approved | generation the species arrived in
species.evolves_from | dimension | Evolves from | | approved | species this one evolves from
species.chain_id | dimension | Chain | | approved | evolution line id
species.is_baby | dimension | Is baby | | approved | baby species
species.is_legendary | dimension | Is legendary | | approved | legendary species
species.is_mythical | dimension | Is mythical | | approved | mythical species
species.stage | dimension | Stage | | approved | 1 = root of its line, 2 = first evolution, 3 = second (rule S2 in build.py)
type_efficacy.attacker | dimension | Attacker | | approved | attacking type
type_efficacy.defender | dimension | Defender | | approved | defending type
coverage.from_species_id | dimension | From species | | approved | last species of the line inside the dataset
coverage.from_name | dimension | From name | | approved | its name
coverage.next_species_id | dimension | Next species | | approved | the next species, outside the dataset
coverage.next_name | dimension | Next name | | approved | its name
coverage.next_generation | dimension | Next generation | | approved | generation the next species arrived in
coverage.note | dimension | Coverage note | | approved | why the line is shown as continuing
```

- **p21**: how many forms does each primary type have?
- **p22**: share of legendary species per generation
- **p23**: which egg group is fastest on average?
- **p24**: top 10 secondary types by average base stat total
- **p25**: species count by evolution stage
- **p26**: trainer win rate by region
## squirrel-census

```
You turn a question about data into chart tiles for DERPYBase Studio.
Answer with ONE JSON object and nothing else:
{"title": str, "tiles": [{"title": str, "rows": [0-3 dimension field ids], "vals": [1-4 measure field ids],
 "viz": "bars|table|sankey|tree|pie|graph", "why": str, "topN": optional 1-50, "sort": optional "desc|asc"}],
 "refusals": [str]}
Measures go in "vals", dimensions in "rows". Use only field ids from the list below. If no measure in the list answers
the question, return "tiles": [] and say why in "refusals". Never invent a field.
Fields (id | role | name | grain | approval | meaning):
sightings | measure | Sightings | | approved | Every sighting (a squirrel may be seen twice; the census counts sightings)
juvenile_share | measure | Juvenile share | | approved | Of sightings with an age recorded
above_ground_share | measure | Above ground | | approved | Of sightings with a location recorded
avg_height | measure | Average height when up | | approved | Measured heights only
approach_rate | measure | Approached people | | approved | Sightings where the squirrel came up to people
runs_from_rate | measure | Ran from people | | approved | Sightings where the squirrel ran from people
fact_sighting.squirrel_tag | dimension | Squirrel tag | | approved | The census's tag: hectare + shift + date + number
fact_sighting.session_id | dimension | Session | | approved | Sighting session (day and shift)
fact_sighting.hectare | dimension | Hectare | | approved | Grid square of the park (row 1-42 north to south; column A-I west to east)
fact_sighting.hectare_squirrel_number | dimension | Hectare squirrel number | | approved | Order of the sighting within its session
fact_sighting.lat | dimension | Lat | | approved | Latitude
fact_sighting.long | dimension | Long | | approved | Longitude
fact_sighting.age | dimension | Age | | approved | Age class
fact_sighting.primary_fur | dimension | Primary fur | | approved | Main fur colour
fact_sighting.highlight_fur | dimension | Highlight fur | | approved | Highlight colours (one or more)
fact_sighting.location | dimension | Location | | approved | Where the squirrel was when first seen
fact_sighting.specific_location | dimension | Specific location | | approved | Sighter's note on where
fact_sighting.color_notes | dimension | Color notes | | approved | Sighter's note on the fur
fact_sighting.running | dimension | Running | | approved | Seen running
fact_sighting.chasing | dimension | Chasing | | approved | Seen chasing
fact_sighting.climbing | dimension | Climbing | | approved | Seen climbing
fact_sighting.eating | dimension | Eating | | approved | Seen eating
fact_sighting.foraging | dimension | Foraging | | approved | Seen foraging
fact_sighting.kuks | dimension | Kuks | | approved | Heard kukking (a chirpy call)
fact_sighting.quaas | dimension | Quaas | | approved | Heard quaaing (can mean a ground predator, a dog say)
fact_sighting.moans | dimension | Moans | | approved | Heard moaning (can mean an air predator, a hawk say)
fact_sighting.tail_flags | dimension | Tail flags | | approved | Seen flagging its tail
fact_sighting.tail_twitches | dimension | Tail twitches | | approved | Seen twitching its tail
fact_sighting.approaches | dimension | Approaches | | approved | Approached people (seeking food)
fact_sighting.indifferent | dimension | Indifferent | | approved | Indifferent to people
fact_sighting.runs_from | dimension | Runs from | | approved | Ran from people
fact_sighting.other_activities | dimension | Other activities | | approved | Other activities noted
fact_sighting.other_interactions | dimension | Other interactions | | approved | Other interactions with people noted
dim_hectare.grid_row | dimension | Grid row | | approved | Row of the grid (1 south end to 42 north end)
dim_hectare.grid_column | dimension | Grid column | | approved | Column of the grid (A west to I east)
dim_session.date | dimension | Session date | | approved | Day
dim_session.shift | dimension | Shift | | approved | Morning or late afternoon
dim_session.weekday | dimension | Session weekday | | approved | Day of the week
```

- **s21**: how often do squirrels run from people in each shift?
- **s22**: average height above ground by location
- **s23**: how many sightings per highlight colour?
- **s24**: top 4 grid columns by sightings
- **s25**: approach rate by age for gray squirrels
- **s26**: acorns buried per day
## erasmus-mobility

```
You turn a question about data into chart tiles for DERPYBase Studio.
Answer with ONE JSON object and nothing else:
{"title": str, "tiles": [{"title": str, "rows": [0-3 dimension field ids], "vals": [1-4 measure field ids],
 "viz": "bars|table|sankey|tree|pie|graph", "why": str, "topN": optional 1-50, "sort": optional "desc|asc"}],
 "refusals": [str]}
Measures go in "vals", dimensions in "rows". Use only field ids from the list below. If no measure in the list answers
the question, return "tiles": [] and say why in "refusals". Never invent a field.
Fields (id | role | name | grain | approval | meaning):
participants | measure | Participants | | approved | People who travelled (or met nationally)
mobilities | measure | Mobilities | | approved | Published rows (groups)
transnational_share | measure | Transnational share | | approved | Participants who crossed a border
avg_duration | measure | Average length | | approved | Days per participant
fewer_opp_share | measure | Fewer-opportunities share | | approved | Participants with fewer opportunities
flow_participants | measure | Participants in a flow | | approved | For Sankey and network edges between countries
fact_mobility.project_id | dimension | Project | | approved | Erasmus+ project reference
fact_mobility.academic_year | dimension | Academic year | | approved | Academic year the mobility falls in
fact_mobility.start_month | dimension | Start month | | approved | Month the mobility began
fact_mobility.end_month | dimension | End month | | approved | Month the mobility ended
fact_mobility.activity | dimension | Activity | | approved | Kind of activity
fact_mobility.nationality | dimension | Nationality | | approved | Participants' nationality (EU-style two-letter codes: EL is Greece; UK the United Kingdom)
fact_mobility.gender | dimension | Gender | | approved | Participants' gender as recorded
fact_mobility.special_needs | dimension | Special needs | | approved | Participants with special needs
fact_mobility.fewer_opportunities | dimension | Fewer opportunities | | approved | Participants with fewer opportunities
fact_mobility.sending_org_id | dimension | Sending org | | approved | Sending organisation
fact_mobility.receiving_org_id | dimension | Receiving org | | approved | Receiving organisation
fact_mobility.sending_country | dimension | Sending country | | approved | Sending country
fact_mobility.receiving_country | dimension | Receiving country | | approved | Receiving country
fact_mobility.is_transnational | dimension | Is transnational | | approved | Sending and receiving countries differ
dim_organisation.name | dimension | Organisation name | | approved | Organisation name as published
dim_organisation.erasmus_code | dimension | Erasmus | | approved | Erasmus organisation code
dim_organisation.city | dimension | Organisation city | | approved | City as published (spellings vary; not merged)
dim_organisation.country_code | dimension | Country | | approved | Country
dim_project.call_year | dimension | Call year | | approved | Year of the call
dim_project.round | dimension | Project round | | approved | Call round
dim_project.national_agency | dimension | National agency | | approved | National agency that funded it
dim_project.agency_country | dimension | Agency country | | approved | Country of that agency
dim_project.key_action | dimension | Key action | | approved | Erasmus+ key action (KA347: youth dialogue meetings)
dim_country.name | dimension | Country name | | approved | Country name
dim_country.group | dimension | Country group | | approved | Programme status in 2014-2020
flow_country_year.academic_year | dimension | Academic year | | approved | Academic year
flow_country_year.sending_country | dimension | Sending country | | approved | From
flow_country_year.receiving_country | dimension | Receiving country | | approved | To
```

- **e21**: how many participants went to each receiving country?
- **e22**: share of participants with fewer opportunities by activity
- **e23**: average stay length by sending country
- **e24**: top 5 cities by mobilities
- **e25**: transnational share per academic year
- **e26**: visa costs by nationality
