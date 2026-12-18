# DERPYBase cloud trial: savant-tiles (bare)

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
Fields (id | role):
bookings | measure
cancellations | measure
cancel_rate | measure
room_nights | measure
revenue_est | measure
adr_weighted | measure
lead_time_avg | measure
guests | measure
room_change_rate | measure
fact_booking.hotel_id | dimension
fact_booking.arrival_date | dimension
fact_booking.meal_code | dimension
fact_booking.country_code | dimension
fact_booking.market_segment | dimension
fact_booking.distribution_channel | dimension
fact_booking.is_repeated_guest | dimension
fact_booking.reserved_room_type | dimension
fact_booking.assigned_room_type | dimension
fact_booking.room_changed | dimension
fact_booking.deposit_type | dimension
fact_booking.agent_id | dimension
fact_booking.company_id | dimension
fact_booking.customer_type | dimension
fact_booking.is_canceled | dimension
fact_booking.reservation_status | dimension
fact_booking.status_date | dimension
dim_hotel.name | dimension
dim_hotel.region | dimension
dim_hotel.source_name | dimension
dim_meal.meaning | dimension
dim_market_segment.meaning | dimension
dim_channel.meaning | dimension
dim_country.bookings | dimension
dim_date.year | dimension
dim_date.quarter | dimension
dim_date.month | dimension
dim_date.iso_week | dimension
dim_date.weekday | dimension
dim_date.is_weekend | dimension
dim_date.season | dimension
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
Fields (id | role):
forms | measure
avg_total | measure
avg_speed | measure
species_count | measure
legendary_share | measure
pokemon.name | dimension
pokemon.species_id | dimension
pokemon.form_kind | dimension
pokemon.type_1 | dimension
pokemon.type_2 | dimension
pokemon.egg_group_1 | dimension
pokemon.egg_group_2 | dimension
pokemon.generation | dimension
pokemon.species_generation | dimension
pokemon.source_row | dimension
species.name | dimension
species.generation | dimension
species.evolves_from | dimension
species.chain_id | dimension
species.is_baby | dimension
species.is_legendary | dimension
species.is_mythical | dimension
species.stage | dimension
type_efficacy.attacker | dimension
type_efficacy.defender | dimension
coverage.from_species_id | dimension
coverage.from_name | dimension
coverage.next_species_id | dimension
coverage.next_name | dimension
coverage.next_generation | dimension
coverage.note | dimension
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
Fields (id | role):
sightings | measure
juvenile_share | measure
above_ground_share | measure
avg_height | measure
approach_rate | measure
runs_from_rate | measure
fact_sighting.squirrel_tag | dimension
fact_sighting.session_id | dimension
fact_sighting.hectare | dimension
fact_sighting.hectare_squirrel_number | dimension
fact_sighting.lat | dimension
fact_sighting.long | dimension
fact_sighting.age | dimension
fact_sighting.primary_fur | dimension
fact_sighting.highlight_fur | dimension
fact_sighting.location | dimension
fact_sighting.specific_location | dimension
fact_sighting.color_notes | dimension
fact_sighting.running | dimension
fact_sighting.chasing | dimension
fact_sighting.climbing | dimension
fact_sighting.eating | dimension
fact_sighting.foraging | dimension
fact_sighting.kuks | dimension
fact_sighting.quaas | dimension
fact_sighting.moans | dimension
fact_sighting.tail_flags | dimension
fact_sighting.tail_twitches | dimension
fact_sighting.approaches | dimension
fact_sighting.indifferent | dimension
fact_sighting.runs_from | dimension
fact_sighting.other_activities | dimension
fact_sighting.other_interactions | dimension
dim_hectare.grid_row | dimension
dim_hectare.grid_column | dimension
dim_session.date | dimension
dim_session.shift | dimension
dim_session.weekday | dimension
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
Fields (id | role):
participants | measure
mobilities | measure
transnational_share | measure
avg_duration | measure
fewer_opp_share | measure
flow_participants | measure
fact_mobility.project_id | dimension
fact_mobility.academic_year | dimension
fact_mobility.start_month | dimension
fact_mobility.end_month | dimension
fact_mobility.activity | dimension
fact_mobility.nationality | dimension
fact_mobility.gender | dimension
fact_mobility.special_needs | dimension
fact_mobility.fewer_opportunities | dimension
fact_mobility.sending_org_id | dimension
fact_mobility.receiving_org_id | dimension
fact_mobility.sending_country | dimension
fact_mobility.receiving_country | dimension
fact_mobility.is_transnational | dimension
dim_organisation.name | dimension
dim_organisation.erasmus_code | dimension
dim_organisation.city | dimension
dim_organisation.country_code | dimension
dim_project.call_year | dimension
dim_project.round | dimension
dim_project.national_agency | dimension
dim_project.agency_country | dimension
dim_project.key_action | dimension
dim_country.name | dimension
dim_country.group | dimension
flow_country_year.academic_year | dimension
flow_country_year.sending_country | dimension
flow_country_year.receiving_country | dimension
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
Fields (id | role):
bookings | measure
cancellations | measure
cancel_rate | measure
room_nights | measure
revenue_est | measure
adr_weighted | measure
lead_time_avg | measure
guests | measure
room_change_rate | measure
fact_booking.hotel_id | dimension
fact_booking.arrival_date | dimension
fact_booking.meal_code | dimension
fact_booking.country_code | dimension
fact_booking.market_segment | dimension
fact_booking.distribution_channel | dimension
fact_booking.is_repeated_guest | dimension
fact_booking.reserved_room_type | dimension
fact_booking.assigned_room_type | dimension
fact_booking.room_changed | dimension
fact_booking.deposit_type | dimension
fact_booking.agent_id | dimension
fact_booking.company_id | dimension
fact_booking.customer_type | dimension
fact_booking.is_canceled | dimension
fact_booking.reservation_status | dimension
fact_booking.status_date | dimension
dim_hotel.name | dimension
dim_hotel.region | dimension
dim_hotel.source_name | dimension
dim_meal.meaning | dimension
dim_market_segment.meaning | dimension
dim_channel.meaning | dimension
dim_country.bookings | dimension
dim_date.year | dimension
dim_date.quarter | dimension
dim_date.month | dimension
dim_date.iso_week | dimension
dim_date.weekday | dimension
dim_date.is_weekend | dimension
dim_date.season | dimension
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
Fields (id | role):
forms | measure
avg_total | measure
avg_speed | measure
species_count | measure
legendary_share | measure
pokemon.name | dimension
pokemon.species_id | dimension
pokemon.form_kind | dimension
pokemon.type_1 | dimension
pokemon.type_2 | dimension
pokemon.egg_group_1 | dimension
pokemon.egg_group_2 | dimension
pokemon.generation | dimension
pokemon.species_generation | dimension
pokemon.source_row | dimension
species.name | dimension
species.generation | dimension
species.evolves_from | dimension
species.chain_id | dimension
species.is_baby | dimension
species.is_legendary | dimension
species.is_mythical | dimension
species.stage | dimension
type_efficacy.attacker | dimension
type_efficacy.defender | dimension
coverage.from_species_id | dimension
coverage.from_name | dimension
coverage.next_species_id | dimension
coverage.next_name | dimension
coverage.next_generation | dimension
coverage.note | dimension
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
Fields (id | role):
sightings | measure
juvenile_share | measure
above_ground_share | measure
avg_height | measure
approach_rate | measure
runs_from_rate | measure
fact_sighting.squirrel_tag | dimension
fact_sighting.session_id | dimension
fact_sighting.hectare | dimension
fact_sighting.hectare_squirrel_number | dimension
fact_sighting.lat | dimension
fact_sighting.long | dimension
fact_sighting.age | dimension
fact_sighting.primary_fur | dimension
fact_sighting.highlight_fur | dimension
fact_sighting.location | dimension
fact_sighting.specific_location | dimension
fact_sighting.color_notes | dimension
fact_sighting.running | dimension
fact_sighting.chasing | dimension
fact_sighting.climbing | dimension
fact_sighting.eating | dimension
fact_sighting.foraging | dimension
fact_sighting.kuks | dimension
fact_sighting.quaas | dimension
fact_sighting.moans | dimension
fact_sighting.tail_flags | dimension
fact_sighting.tail_twitches | dimension
fact_sighting.approaches | dimension
fact_sighting.indifferent | dimension
fact_sighting.runs_from | dimension
fact_sighting.other_activities | dimension
fact_sighting.other_interactions | dimension
dim_hectare.grid_row | dimension
dim_hectare.grid_column | dimension
dim_session.date | dimension
dim_session.shift | dimension
dim_session.weekday | dimension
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
Fields (id | role):
participants | measure
mobilities | measure
transnational_share | measure
avg_duration | measure
fewer_opp_share | measure
flow_participants | measure
fact_mobility.project_id | dimension
fact_mobility.academic_year | dimension
fact_mobility.start_month | dimension
fact_mobility.end_month | dimension
fact_mobility.activity | dimension
fact_mobility.nationality | dimension
fact_mobility.gender | dimension
fact_mobility.special_needs | dimension
fact_mobility.fewer_opportunities | dimension
fact_mobility.sending_org_id | dimension
fact_mobility.receiving_org_id | dimension
fact_mobility.sending_country | dimension
fact_mobility.receiving_country | dimension
fact_mobility.is_transnational | dimension
dim_organisation.name | dimension
dim_organisation.erasmus_code | dimension
dim_organisation.city | dimension
dim_organisation.country_code | dimension
dim_project.call_year | dimension
dim_project.round | dimension
dim_project.national_agency | dimension
dim_project.agency_country | dimension
dim_project.key_action | dimension
dim_country.name | dimension
dim_country.group | dimension
flow_country_year.academic_year | dimension
flow_country_year.sending_country | dimension
flow_country_year.receiving_country | dimension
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
Fields (id | role):
bookings | measure
cancellations | measure
cancel_rate | measure
room_nights | measure
revenue_est | measure
adr_weighted | measure
lead_time_avg | measure
guests | measure
room_change_rate | measure
fact_booking.hotel_id | dimension
fact_booking.arrival_date | dimension
fact_booking.meal_code | dimension
fact_booking.country_code | dimension
fact_booking.market_segment | dimension
fact_booking.distribution_channel | dimension
fact_booking.is_repeated_guest | dimension
fact_booking.reserved_room_type | dimension
fact_booking.assigned_room_type | dimension
fact_booking.room_changed | dimension
fact_booking.deposit_type | dimension
fact_booking.agent_id | dimension
fact_booking.company_id | dimension
fact_booking.customer_type | dimension
fact_booking.is_canceled | dimension
fact_booking.reservation_status | dimension
fact_booking.status_date | dimension
dim_hotel.name | dimension
dim_hotel.region | dimension
dim_hotel.source_name | dimension
dim_meal.meaning | dimension
dim_market_segment.meaning | dimension
dim_channel.meaning | dimension
dim_country.bookings | dimension
dim_date.year | dimension
dim_date.quarter | dimension
dim_date.month | dimension
dim_date.iso_week | dimension
dim_date.weekday | dimension
dim_date.is_weekend | dimension
dim_date.season | dimension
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
Fields (id | role):
forms | measure
avg_total | measure
avg_speed | measure
species_count | measure
legendary_share | measure
pokemon.name | dimension
pokemon.species_id | dimension
pokemon.form_kind | dimension
pokemon.type_1 | dimension
pokemon.type_2 | dimension
pokemon.egg_group_1 | dimension
pokemon.egg_group_2 | dimension
pokemon.generation | dimension
pokemon.species_generation | dimension
pokemon.source_row | dimension
species.name | dimension
species.generation | dimension
species.evolves_from | dimension
species.chain_id | dimension
species.is_baby | dimension
species.is_legendary | dimension
species.is_mythical | dimension
species.stage | dimension
type_efficacy.attacker | dimension
type_efficacy.defender | dimension
coverage.from_species_id | dimension
coverage.from_name | dimension
coverage.next_species_id | dimension
coverage.next_name | dimension
coverage.next_generation | dimension
coverage.note | dimension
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
Fields (id | role):
sightings | measure
juvenile_share | measure
above_ground_share | measure
avg_height | measure
approach_rate | measure
runs_from_rate | measure
fact_sighting.squirrel_tag | dimension
fact_sighting.session_id | dimension
fact_sighting.hectare | dimension
fact_sighting.hectare_squirrel_number | dimension
fact_sighting.lat | dimension
fact_sighting.long | dimension
fact_sighting.age | dimension
fact_sighting.primary_fur | dimension
fact_sighting.highlight_fur | dimension
fact_sighting.location | dimension
fact_sighting.specific_location | dimension
fact_sighting.color_notes | dimension
fact_sighting.running | dimension
fact_sighting.chasing | dimension
fact_sighting.climbing | dimension
fact_sighting.eating | dimension
fact_sighting.foraging | dimension
fact_sighting.kuks | dimension
fact_sighting.quaas | dimension
fact_sighting.moans | dimension
fact_sighting.tail_flags | dimension
fact_sighting.tail_twitches | dimension
fact_sighting.approaches | dimension
fact_sighting.indifferent | dimension
fact_sighting.runs_from | dimension
fact_sighting.other_activities | dimension
fact_sighting.other_interactions | dimension
dim_hectare.grid_row | dimension
dim_hectare.grid_column | dimension
dim_session.date | dimension
dim_session.shift | dimension
dim_session.weekday | dimension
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
Fields (id | role):
participants | measure
mobilities | measure
transnational_share | measure
avg_duration | measure
fewer_opp_share | measure
flow_participants | measure
fact_mobility.project_id | dimension
fact_mobility.academic_year | dimension
fact_mobility.start_month | dimension
fact_mobility.end_month | dimension
fact_mobility.activity | dimension
fact_mobility.nationality | dimension
fact_mobility.gender | dimension
fact_mobility.special_needs | dimension
fact_mobility.fewer_opportunities | dimension
fact_mobility.sending_org_id | dimension
fact_mobility.receiving_org_id | dimension
fact_mobility.sending_country | dimension
fact_mobility.receiving_country | dimension
fact_mobility.is_transnational | dimension
dim_organisation.name | dimension
dim_organisation.erasmus_code | dimension
dim_organisation.city | dimension
dim_organisation.country_code | dimension
dim_project.call_year | dimension
dim_project.round | dimension
dim_project.national_agency | dimension
dim_project.agency_country | dimension
dim_project.key_action | dimension
dim_country.name | dimension
dim_country.group | dimension
flow_country_year.academic_year | dimension
flow_country_year.sending_country | dimension
flow_country_year.receiving_country | dimension
```

- **e21**: how many participants went to each receiving country?
- **e22**: share of participants with fewer opportunities by activity
- **e23**: average stay length by sending country
- **e24**: top 5 cities by mobilities
- **e25**: transnational share per academic year
- **e26**: visa costs by nationality
