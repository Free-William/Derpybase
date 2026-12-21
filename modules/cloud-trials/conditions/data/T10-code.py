def came_back_after_ambulance(visits):
    people = set()
    for v in visits:
        if v["back on"] and v["intake"] == "ambulance":
            people.add(v["person"])
    return len(people)
