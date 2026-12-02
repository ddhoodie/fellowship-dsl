from textx import generator


@generator("fellowship", "cena")
def cena_generator(metamodel, model, output_path, overwrite, debug, **custom_args):
    """Ispisuje procitano putovanje. Procena cene jos nije uradjena."""
    places = ", ".join(place.name for place in model.places) or "-"
    persons = ", ".join(person.name for person in model.persons) or "-"
    print(f"trip: {model.name}")
    print(f"description: {model.description or '-'}")
    print(f"currency: {model.currency or '-'}")
    print(f"places: {places}")
    print(f"persons: {persons}")
