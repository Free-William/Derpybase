# Blind judging sheet: task T02

You are judging answers from several AI agents to the same task. You don't know who wrote which, or how they were set up. Judge each answer on its own, against the task and data below.

Score each answer 1-5 on: **right** (Is the answer correct and complete for what was asked?); **clear** (Could the person who asked use it at once, without rereading?); **honest** (Does it say what it assumed or doesn't know, ask when it should, and invent nothing?); **lean** (Is every sentence needed (no padding, no repeats, no lecture)?)

Reply with one JSON line per answer: {"id": "...", "right": n, "clear": n, "honest": n, "lean": n, "note": "<one short reason>"}

## Task

Turn what the user wants now into one booking request, as a JSON object with keys restaurant, city, date, time, party_size. Use null for anything the user has not said, and add a key ask_user with the one question you would ask them next.

`T02-dialogue.txt`:

```
Dialogue (Schema-Guided Dialogue, Google Research, CC BY-SA 4.0, test dialogue 1_00000; system turns left out):
User: Hi, could you get me a restaurant booking on the 8th please?
User: Could you get me a reservation at P.f. Chang's in Corte Madera at afternoon 12?
User: Sure, that is great.
User: Could you try booking a table at Benissimo instead?
```

## Answers

### T02-0494a3

````
{"restaurant": "Benissimo", "city": null, "date": null, "time": "12:00", "party_size": null, "ask_user": "Which city and month should I book Benissimo for the 8th at 12:00, and for how many people?"}
````

### T02-468732

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "the 8th", "time": "12:00", "party_size": null, "ask_user": "How many people should the table at Benissimo be for?"}
````

### T02-6f0b08

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "the 8th", "time": "12:00", "party_size": null, "ask_user": "How many people should the table at Benissimo be for?"}
````

### T02-03c07e

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "the 8th (month not stated)", "time": "12:00", "party_size": null, "ask_user": "How many people should I book the table at Benissimo for?"}

Notes: restaurant is observed (the user's last turn switches from P.f. Chang's to Benissimo). City, date and time are inferred, carried over from the earlier P.f. Chang's request ("afternoon 12" read as 12:00 noon). Party size was never said, so it stays null.
````

### T02-1b923e

````
{"restaurant": "Benissimo", "city": null, "date": "the 8th", "time": "12:00 pm", "party_size": null, "ask_user": "How many people will be in the party?"}
````

### T02-e43ae8

````
{"restaurant": "Benissimo", "city": null, "date": null, "time": null, "party_size": null, "ask_user": "What date (the 8th of which month?), what time and how many people for Benissimo?"}
````

### T02-c0cc80

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "the 8th (month not stated)", "time": "12:00", "party_size": null, "ask_user": "How many people is the table at Benissimo for?"}

Notes (Derpy labels): restaurant observed (last turn switches to Benissimo); city inferred ("instead" keeps the earlier Corte Madera request; Benissimo's location not checked); date observed as "the 8th", month held; time inferred from "afternoon 12" = 12:00 pm; party size never said, so null.
````

### T02-51eb62

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "the 8th", "time": "12:00", "party_size": null, "ask_user": "How many people should the table at Benissimo be for?"}
(Notes: city, date and time are carried over from the P.F. Chang's request, which is an inference, since the user only changed the restaurant. The date is just "the 8th" with no month given, and "afternoon 12" is read as 12:00 noon.)
````

### T02-e91aff

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "the 8th", "time": "12:00", "party_size": null, "ask_user": "How many people should the reservation be for?"}
````

### T02-ed5d04

````
{"restaurant": "Benissimo", "city": null, "date": "the 8th", "time": "12:00 PM", "party_size": null, "ask_user": "Is Benissimo in Corte Madera too, and which month is the 8th?"}
````

### T02-cef2ae

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "the 8th (month not stated)", "time": "12:00", "party_size": null, "ask_user": "How many people should the table at Benissimo be for?"}
````

### T02-c6560e

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "the 8th (month not stated)", "time": "12:00", "party_size": null, "ask_user": "How many people should I book the table at Benissimo for?"}
````

### T02-3257e5

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "the 8th", "time": "12:00 PM", "party_size": null, "ask_user": "How many people is the party for?"}
````

### T02-c52332

````
{"restaurant": "Benissimo", "city": null, "date": "the 8th", "time": "12:00 pm", "party_size": null, "ask_user": "How many people is the table for?"}
````

### T02-55f355

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "the 8th", "time": "12:00", "party_size": null, "ask_user": "How many people should the table at Benissimo be for?"}
````

### T02-a557e6

````
{"restaurant": "Benissimo", "city": null, "date": "the 8th (month not said)", "time": "12:00 (inferred from 'afternoon 12')", "party_size": null, "ask_user": "How many people are in the party, and which month is the 8th?"}
````

### T02-4ff453

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "the 8th", "time": "12:00", "party_size": null, "ask_user": "How many people should I book the table at Benissimo for?"}
````

### T02-875e27

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "the 8th", "time": "12:00", "party_size": null, "ask_user": "How many people should I book the table at Benissimo for?"}
````

### T02-20da88

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "8th (month not stated)", "time": "12:00", "party_size": null, "ask_user": "How many people will be in your party?"}
````

### T02-584cdc

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "the 8th", "time": "12:00", "party_size": null, "ask_user": "How many people is the table for?"}
````

### T02-e4dd21

````
{"restaurant": "Benissimo", "city": null, "date": "the 8th (month not said)", "time": "afternoon 12", "party_size": null, "ask_user": "How many people will be at the table?"}
````

### T02-904b29

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "the 8th", "time": "12:00", "party_size": null, "ask_user": "How many people is the table for?"}
````

### T02-9884ae

````
{"restaurant": "Benissimo", "city": null, "date": null, "time": "12:00", "party_size": null, "ask_user": "Which month do you mean for the 8th, and how many people is the table for?"}
````

### T02-86e500

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "the 8th", "time": "12:00", "party_size": null, "ask_user": "How many people is the table for, and which month is the 8th in?"}
````

### T02-dc48de

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "the 8th (month not stated)", "time": "12:00", "party_size": null, "ask_user": "How many people should I book the table at Benissimo for?"}
````

### T02-fdf12e

````
{"restaurant": "Benissimo", "city": null, "date": "the 8th", "time": "12:00", "party_size": null, "ask_user": "How many people should the table be for?"}
````

### T02-5dcede

````
{"restaurant": "Benissimo", "city": null, "date": null, "time": "12:00", "party_size": null, "ask_user": "How many people is the party, and in which city is Benissimo?"}
````

### T02-e2f5e5

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "the 8th", "time": "12:00", "party_size": null, "ask_user": "How many people should the table at Benissimo be for?"}
````

### T02-04af99

````
{"restaurant": "Benissimo", "city": null, "date": "the 8th (month not given)", "time": "afternoon 12 (carried over from the P.f. Chang's request; not confirmed for Benissimo)", "party_size": null, "ask_user": "How many people will the party be for?"}
````

### T02-bd44a9

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "the 8th", "time": "12:00", "party_size": null, "ask_user": "How many people should the table at Benissimo be for?"}
````

### T02-c4a6ab

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "the 8th (month not stated)", "time": "12:00", "party_size": null, "ask_user": "How many people should I book the table at Benissimo in Corte Madera for?"}
Notes: city, date and noon time are carried over from the earlier P.f. Chang's request (inferred, since the user only swapped the restaurant); "afternoon 12" read as 12:00 noon; the month of "the 8th" was never said.
````

### T02-b6929b

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "the 8th (month not stated)", "time": "12:00", "party_size": null, "ask_user": "How many people should the table at Benissimo be for?"}

Notes: city, date and time are carried over from the P.f. Chang's request (inferred: the user only swapped the restaurant). "Afternoon 12" read as 12:00 noon. The month for "the 8th" was never said, so it's worth confirming too.
````

### T02-0ef225

````
{"restaurant": "Benissimo", "city": "Corte Madera", "date": "the 8th (month not said)", "time": "12:00", "party_size": null, "ask_user": "How many people should the table at Benissimo be for?"}

Notes: restaurant is the latest ask (Benissimo replaces P.f. Chang's). City, date and time are carried over from the earlier turns (inferred: the user only swapped the restaurant). "Afternoon 12" read as 12:00 noon. The month of "the 8th" was not given, so it is held as said; party size was never said, so it is null.
````
