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

### T02-2acbbe

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book for?"}
````

### T02-51e1f0

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book the table for?"}
````

### T02-cd0ca3

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"8th","time":"12:00","party_size":null,"ask_user":"How many people should I book the table for?"}
````

### T02-cf8dc5

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book the table for?"}
````

### T02-01002d

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"8th","time":"12:00","party_size":null,"ask_user":"How many people should I book the table for?"}
````

### T02-610b8a

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00 PM","party_size":null,"ask_user":"How many people should I book the table for?"}
````

### T02-4602eb

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book the table for?"}
````

### T02-c6d3b7

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book the table for?"}
````

### T02-eb4dcd

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book for?"}
````

### T02-cf3b10

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book the table for?"}
````

### T02-03ba59

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book for?"}
````

### T02-d7dcc5

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"8th","time":"12:00","party_size":null,"ask_user":"How many people should I book the table for?"}
````

### T02-0c87ae

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book for?"}
````

### T02-ebbeb0

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book for?"}
````

### T02-3ab0a1

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people will be dining?"}
````

### T02-0c2706

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book for?"}
````

### T02-e3d34e

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00 PM","party_size":null,"ask_user":"How many people will be dining?"}
````

### T02-7b1c33

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book for?"}
````

### T02-336ea7

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00 PM","party_size":null,"ask_user":"How many people should I book the table for?"}
````

### T02-2125f1

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book for?"}
````

### T02-3c57ac

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00 PM","party_size":null,"ask_user":"How many people should I book the table for?"}
````

### T02-d6f862

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book the table for?"}
````

### T02-5aa18b

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book the table for?"}
````

### T02-89ba5c

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book the table for?"}
````

### T02-f46b8c

````
{"restaurant":"Benissimo","city":"Corte Madera","date":null,"time":"12:00","party_size":null,"ask_user":"How many people should I book for on the 8th?"}
````

### T02-1b7276

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book for?"}
````

### T02-844407

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book the table for?"}
````

### T02-77d0f7

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book for?"}
````

### T02-710ef7

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book the table for?"}
````

### T02-50132f

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book the table for?"}
````

### T02-c17bf5

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book for?"}
````

### T02-a5ef80

````
{"restaurant":"Benissimo","city":"Corte Madera","date":"the 8th","time":"12:00","party_size":null,"ask_user":"How many people should I book for?"}
````
