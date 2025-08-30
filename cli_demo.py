from civicassist_core import search_services, life_event_recommendations, format_card

def run():
    print("CivicAssist demo. Type 'event' or a query. Type 'quit' to exit.")
    state = "SA"
    postcode = "5038"
    age = "25-44"
    while True:
        raw = input("> ").strip()
        if raw.lower() in {"quit","exit"}:
            break
        if raw.lower().startswith("event"):
            ev = raw[5:].strip() or "Lost my job"
            items = life_event_recommendations(ev, state, postcode, age)
            for it in items:
                print(format_card(it))
        else:
            items = search_services(raw, state=state, postcode=postcode, age_group=age)
            for it in items:
                print(format_card(it))
    print("Goodbye")

if __name__ == "__main__":
    run()
