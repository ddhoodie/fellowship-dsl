# Fellowship: A domain-specific language for planning group trips

## Motivation

Over the past 4 to 5 years, through our student days and many shared trips with different groups of friends, we have run into the same organizational problem: planning a group trip always turns into an exhausting and chaotic debate. Matching free days, destination preferences, personal conflicts, visa rules, and social wishes ("I'll go only if X goes, but I won't go with Y") through unstructured chats and messages is almost impossible to bring to a common result without leaving someone unhappy. As the end of our studies and the move into working life get closer, free time gets scarcer, and obligations and differences in schedules make organizing even harder.

This project comes from the need to remove that chaos. Instead of endless arguments, we need a tool that lets everyone state their conditions clearly, while the computer finds the overlap of all wishes, or explains why an agreement is not possible at that moment.

The same chaos starts once the research begins. Someone sends a link to an apartment, someone a ticket price, someone "come on, split it by five". Fellowship keeps those findings in the same file, next to people's conditions, and builds an estimate for a group that can actually go.

## Core idea

Fellowship is a domain-specific language for group travel. The grammar and the processing of the file are done in textX, as the course requires. The file extension is .fellas. The language is registered so that the textX tool can see it, and the check of conditions and the price estimate run as a generator. The language comes with a language server, through textX-LS and the Language Server Protocol, so that syntax highlighting, red underlines on errors, and completion of person and place names work in the editor. The package is installed with pip and described in pyproject.toml. The code is public on GitHub, under an OSI license.

The goal of the language is one file instead of an agreement in a chat. Each person writes when they are free, who they want to go with, and what does not suit them. In the same file someone enters what they found for a place: stays, tickets, cars. The program looks for groups that pass those conditions and, for a group that passes, estimates the price from the findings that were entered.

## How the language is written

The whole file is one trip block. It holds the trip name, the description, the currency, the places, and the people. A trip can pull in other .fellas files with import. An imported file holds only place and person. The order of blocks, and of fields inside a block, does not matter, except inside a person's calendar, where free, except, and keep are nested.

Names of people and places are words without quotes and without spaces: ana, budva. The name of a particular stay, flight, bus, or car goes in quotes, because it can contain a space. Descriptions and links are text in quotes.

A date is written as day-month-year, with two digits for the day and the month: 05-07-2026. A range is written with two dots, and both ends are included. A single day is just that date. A period list may also use weekends and workdays. weekends are Saturday and Sunday. workdays are Monday through Friday. A list goes in square brackets. Prices are numbers, they may have a decimal part, and they are not negative. Every price is in the currency given in the trip.

A name that is mentioned does not have to have its block yet. Ana can say she knows Marko, and person marko can be added later. The same goes for a place: budva can appear in a wish or a refusal before place budva. knows [marko] without person marko is allowed. Marko then does not enter groups.

An estimate for a place starts only once that place block has at least one stay and at least one transport. Until then, there is nothing to calculate for that place. Once at least one stay and one transport are entered, only what is written is used. If only a bus is written, there is no flight and no car. If one stay is written, that stay is the only option.

If knows, partner, or visas is left out on a person, the person does not have it. If a field is left out of a wish, the person has no condition on it.

A group has at least two people. A group of one person can pass only if someone explicitly allows 1 in people, and only when that range allows that one person.

A person who has neither wants nor refuses for a place can join a group for that place, if the other conditions pass (visa, free days, and other people's refusals). A proposal is still generated when nobody has wants for that place, if the group otherwise passes.

Several windows of free days are not merged into one. A July window and an August window stay two separate periods, and the trip has to fit into one continuous overlap.

days is the number of nights that are paid for. Leaving on 8 July and returning on 14 July is 6 nights. The free period has to cover both the day of departure and the day of return. The number of nights is the difference between those two dates.

## Trip

```
trip "Summer 2026" {
    description "A shared summer holiday after the exams"
    currency eur

    place budva {
    }

    person ana {
    }
}
```

- trip "Summer 2026" is the name of the trip.
- description is a short description. It can be left out.
- currency is the currency of every price in the file. It is written once. Examples: eur, rsd, usd.
- The place and person blocks from the later sections sit inside this trip. The empty braces here only show the spot. In a real file, the contents from the following examples go inside. Instead of a local block, place and person may also arrive through import.

## Place

```
place budva {
    description "A seaside resort on the Montenegrin coast"
    requires_visa schengen

    stays {
        stay "Apartman Rozino" {
            quality medium
            fits 3
            price_per_night 150
            link "https://example.com/rozino"
            area "center"
            description "close to the beach, June is free"
        }
        stay "House on the hill" {
            quality high
            fits 4
            price_per_night_per_person 45
            link "https://example.com/brdo"
            description "a wider view, farther from the sea"
        }
    }

    transports {
        flight "10 July" {
            way return
            departs 10-07-2026
            returns 17-07-2026
            price_per_person 80
        }
        flight "10 September" {
            way return
            departs 10-09-2026
            returns 17-09-2026
            price_per_person 200
        }
        bus "Lasta" {
            way oneway
            departs 08-07-2026
            price_per_person 25
        }
        car "Fiat" {
            seats 4
            price 280
        }
        car "Van" {
            seats 8
            price_per_person 35
            count 1
        }
    }
}
```

- place budva introduces a place. The name is what is written in wants and refuses. A wish or a refusal for Budva may appear before this block, because the place can be added later.
- description is a description of the place. It can be left out. The text is not interpreted: if a date or a price appears in the description, it does not enter the calculation.
- requires_visa schengen means that every person in the group for this place must have that visa. If the field is missing, no visa is required. The visa name is a word, the same word that appears in visas on a person.

Accommodation:

- stays holds one or more stay blocks, everything someone found: an apartment, a house, a room.
- stay "Apartman Rozino" is the name of that finding.
- quality is low, medium, or high, as the person who found it judged that stay. The field is always written.
- fits is how many people the listing is for. A whole number, at least 1. It is used to choose the price sample. A group of 4 can still get an estimate from a listing for 3.
- price_per_night is the price of the whole stay for one night. price_per_night_per_person is the price per person for one night. Exactly one of the two is written. Both writings become the same thing: 150 and fits 3 become 50 per person, 45 per person and fits 4 become 180 for the whole stay.
- link, area, and description can be left out. link is the address of the listing, area is the part of the place, description is what the finder saw. None of that enters the formula.

One sample is chosen from the findings for a given level and a given group of N people:

- Only stay blocks whose quality is accepted by every person in the group who wrote quality are considered. A person who did not write quality accepts all three levels. If more than one level passes, each level is a separate variant, with its own estimate.
- If a listing exists with fits equal to N, that one is taken. An exact capacity wins even when a neighboring listing, after scaling, is cheaper.
- If there is no exact one, the listing whose fits is closest to N is taken. The price per person from that listing is multiplied by N. A listing for 3 at 150 and a group of 4 give 50 per person and 200 per night.
- If two listings are equally close, the cheaper price per person is taken. Both stay recorded with the estimate. If the price per person is the same as well, one of them is taken, and the estimate says which.
- Every estimate also carries the difference between fits and N.
- Two listings are not added together into one stay. One plan uses one sample.
- The accommodation price for the stay is the price per night times the number of nights. Because days is a range, this comes out as a range, from the fewest to the most accepted nights.

Transport:

- transports holds the flights, buses, and cars that were found. flight, bus, and car can be repeated, each finding on its own.
- The name in quotes is how the finder labeled it.
- For flight and bus, price_per_person is the price of one ticket. way is return or oneway. departs is the day of departure. For return, returns is also written, the day of coming back. For oneway there is no returns field.
- A ticket is a reference for roughly how much the transport would cost. The date and the price are what matter. The days range and the number of nights between departure and return do not enter this calculation.
- For return, the price is divided by 2, and that half is the price for the departure date. A return ticket of 80 on 10 July gives 40 per person for that date. A return ticket of 200 on 10 September gives 100 per person for that date.
- For oneway, the whole price applies to the departure date. It is not multiplied by two.
- When the group travels on some other day, the closer of the found departure dates is taken, together with its price. For return, closeness to departs is what matters. returns does not choose the day. That is a reference, not a ticket for their exact day. If they want to go about a month from one of those two dates, the estimate is the price of the one that is closer.
- Two tickets on the same day: the cheaper one is taken, and the other stays recorded. If they have the same price, one of them is taken, and it is stated which.
- car has no dates. seats is the number of seats, at least 1. price is the price of the whole vehicle for the trip to that place. price_per_person is the price per person when the car is full. Exactly one of the two is written. From 280 and 4 seats comes 70 per person when the car is full. From 35 per person and 8 seats comes 280 for the vehicle.
- The number of vehicles is N divided by seats, rounded up. The full price of the vehicle is multiplied by that number, then divided by N. Four people in a car with five seats still split the full price of one car. An empty seat is not taken off the bill.
- count is how many such vehicles we have. If it is left out, as many identical ones are taken as the formula asks for. If count is written and the group needs more vehicles than count allows, that car does not apply to that group.
- Several car blocks are different listings. The one whose total price for this group comes out lowest is taken, among those the group fits into.
- Seats in a car are a limit. If the group does not fit into the allowed number of vehicles, that transport does not exist for them.
- Every mode of transport that all members accept, and that the place has, is a separate variant. A person who did not write transport accepts everything that was entered.

## Person

```
person ana {
    knows [marko, petar]
    partner marko
    visas [schengen]
    free 01-07-2026 .. 31-07-2026 {
        except 15-07-2026 .. 20-07-2026 {
            keep weekends
        }
    }
}

person marko {
    partner ana
    visas [schengen]
    free 01-07-2026 .. 31-07-2026 {
        except weekends
    }
}

person petar {
    visas [schengen]
    free [ 06-07-2026 .. 16-07-2026 ]
}

person jovan {
    visas [schengen]
    free [ 01-07-2026 .. 31-07-2026 ]
}

person mila {
    visas [schengen]
    free [ 01-07-2026 .. 31-07-2026 ]
}
```

- person ana introduces a person. The name is used in knows, partner, and in other people's conditions.
- knows is the list of people this person knows. The link works in both directions: if Ana lists Marko, Marko knows Ana too. Left out, it means the person knows nobody through this field.
- partner is the person they are in a relationship with. Then both have each other as a partner, and they know each other. If both sides name a partner, it has to be the same person. Otherwise it is an error. Left out, it means there is no partner. with partner in a wish, without a partner field, is an error.
- visas is the list of visas the person has. Left out, it means they have none. The names are words, the same as in requires_visa.
- free is when the person can be on a trip, including the day of departure and the day of return. except removes days from its free. keep restores days only from its except. except must fit inside free. keep must fit inside except. Otherwise it is an error. A list may hold a date, a range, weekends, and workdays. A single day is just that date. Several free blocks are separate windows and are not merged. The simple form remains: free [ 08-07-2026 .. 22-07-2026 ]. Without free the person has no free day, so they cannot join a group.
- Petar, Jovan, and Mila have neither wants nor refuses. They can join a group for a place, and a proposal is still generated. They are placed into anything, because they have no refuses, unless someone else removes them.

## Wishes

A wants block sits inside person. One person can have several wants blocks, for different places.

```
wants budva {
    transport [car, bus]
    with partner
    only_if petar or jovan
    without [mila]
    days 5..10
    dates [
        01-07-2026 .. 31-08-2026
    ]
    seasons [summer]
    quality [medium, high]
    people 2..5
    budget 400
}
```

The same only_if can also be written like this. These are separate examples of the writing, not three conditions at once.

```
only_if petar
only_if petar or marko
only_if petar and marko
only_if petar and (marko or jovan)
```

- wants budva means the person wants that place, under the conditions in the block.
- transport is the acceptable transport: one word or a list. The values are car, bus, and flight.
- only_if is who must go. and and or are allowed. and binds tighter than or. Parentheses change the order. petar or marko and jovan is petar or (marko and jovan).
- without is the list of people they will not join that group with. One name is enough, or a list. If anyone from the list is in the group, this person does not enter that group.
- days is the acceptable number of nights: one number or a range. days 7 means exactly 7 nights. days 5..10 means from 5 to 10, both ends included.
- dates are the dates within which they agree to go to this place, the same shape as free. The trip has to fall both inside this and inside the free periods of every member of the group.
- seasons are the seasons: spring, summer, autumn, winter, one or a list. winter is 01-12 through the end of February, spring 01-03 .. 30-06, summer 15-06 .. 15-09, autumn 01-09 .. 31-10. Seasons may overlap. A day in two seasons passes if the person accepts at least one. The whole stay, from departure to return, has to fall in the requested season.
- quality is the acceptable level of stay, the same three levels as on stay. One level or a list.
- people is the acceptable size of the whole group, a number or a range. The group has to fall inside the range of every member who wrote people. The default lower bound is 2, and it applies to a member who did not write people.
- budget is how much that person will pay at most for this whole trip, for themselves, in the trip currency. If the estimate comes out higher, the plan still stands. The overrun stays recorded next to that person. Budget does not choose which plan wins, it is only a note. (We might add ±10% of the budget here: if it goes over by that much it is still okay, otherwise it is not.)
- A field that is not written does not constrain the person. Ana without seasons accepts every season that her dates cover.

The conditions of one wish apply together. A person enters a group for that place only if all of their written conditions pass. The visa of the place applies to every member of the group, including those who did not write a wish.

## Refusals

A refuses block sits inside person. Brussels in the example has its own place block in the same trip. It is left out here so that the refusal stays short.

```
refuses {
    brussels {}
    budva {
        seasons [winter]
        transport [bus]
    }
    budva {
        if_going [jovan]
    }
}
```

- brussels {} means the person does not go to Brussels under any condition.
- One budva block with several fields refuses Budva when all of those fields hold at once. In the example that is a winter trip by bus.
- The same place can appear in two blocks. Each block is a separate refusal. The second budva block refuses every Budva in which Jovan goes, regardless of season and transport.
- seasons, transport, and dates have the same meaning as in wants. Here they describe when the refusal applies.
- if_going is a list of people. When that block applies, it is enough that anyone from the list is in the group. This also covers someone who has no wants for that place and would otherwise be included.
- without in a wish and if_going in a refusal do the same thing to the makeup of the group: this person is not in a group together with the people listed. without is written on a wish, if_going on a refusal.
- An empty refuses block is not written. A person who never mentions a place can still join a group for it.

## Installation and check

Python 3.10 or newer is required. On Windows the command is `py`, because `python` and `pip` are not on PATH.

From this folder:

```
py -m venv .venv
.venv\Scripts\activate
pip install -e .
textx check examples/leto.fellas
textx generate examples/leto.fellas --target cena
```

`textx list-languages` should show `fellowship (*.fellas)`.

## Editor support (textX-LS / LSP)

Installing `fellowship` also installs `textx-ls-server`, `textx-gen-coloring`, and `textx-gen-vscode`, registers `fellowship (*.fellas)` with **textX-LS**, and provides the `fellowship-ls` language server extending `textX-LS` with context-aware completion for `.fellas` files.

### What works in the editor

- **Syntax highlighting (TextMate)**: generated directly from [fellowship.tx](src/fellowship/fellowship.tx) via `textx-gen-coloring` / `textX-LS`.
- **Live diagnostics**: syntax and semantic errors are underlined as you open and edit `.fellas` files.
- **Completion** via `fellowship-ls`:
  - **Person names** where the language expects a person: `knows [...]`, `partner`, `only_if` (including after `and`, `or`, `(`), `without`, and `if_going`.
  - **Place names** where the language expects a place: `wants` and entries inside `refuses { ... }`.
  - Names are collected from the current file, imported `.fellas` files, and sibling `.fellas` files in the same folder (for example, editing `examples/people.fellas` completes `budva` from `examples/budva.fellas`).
  - Field values (`car`/`bus`/`flight`, `spring`/`summer`/`autumn`/`winter`, `low`/`medium`/`high`, `return`/`oneway`, `weekends`/`workdays`, visas) and block keywords also complete.

### Setup

1. Install the package in your virtual environment:

```
pip install -e .
```

2. **VS Code (textX extension)**:
   - Install the **textX** extension (`textX.textx`) from the VS Code Marketplace.
   - Point its Python interpreter setting to the `.venv` where `fellowship` is installed (or run `textX: Install project` in editable mode from the Command Palette for this folder).
   - Open any `.fellas` file (e.g. `examples/leto.fellas`) for syntax highlighting and live diagnostics.

3. **Running the language server with completion (`fellowship-ls`)**:
   - Over STDIO (default — for VS Code, Neovim, or any LSP client):

```
fellowship-ls --stdio
```

   - Or over TCP:

```
fellowship-ls --tcp --host 127.0.0.1 --port 8080
```

4. **Generating the TextMate syntax highlighting grammar manually (optional)**:

```
textx generate src/fellowship/fellowship.tx --target textmate --name fellowship -o fellowship.tmLanguage.json --overwrite
```

