# Fellowship: A Domain-Specific Language for Group Trip Planning

## 1. Motivation

Over the past 4 to 5 years of university life and numerous trips with different groups of friends, we have repeatedly faced the same organizational problem: planning a group trip often turns into an exhausting and chaotic debate. Reconciling everyone's availability, destination preferences, personal conflicts, visa requirements, and social preferences ("I'll only go if X goes, but I don't want to go with Y") through unstructured chats and messages is almost impossible without leaving someone dissatisfied. As graduation and the transition into professional life approach, free time becomes scarcer, while obligations and scheduling differences make organizing trips increasingly difficult.

This project aims to eliminate that chaos. Instead of endless discussions, we need a tool that allows everyone to clearly define their conditions, while the computer automatically finds compatible combinations of preferences—or precisely explains why an agreement is not possible at a given time.

## 2. Core Concept

**Fellowship** is a domain-specific language (`textX`) that replaces chaotic group-chat planning with a single `.fellas` configuration file. Using declarative syntax organized by participant, users define their availability, visas, social relationships, and personal preferences or restrictions (such as preferred transport, trip duration, accommodation tier, and travel companions). The built-in catalog contains only the geographical hierarchy of continents, countries, and cities/places. The organizer researches and enters accommodation, price, and transport information for each specific trip.

The language engine automatically combines and checks participant constraints (dates, visas, social relationships, desired destinations, transport, and accommodation tier), returning viable group combinations and trip plans or precise diagnostics explaining why an agreement cannot be reached. Prices entered by the user are informational; the system does not estimate or automatically calculate the total cost of a trip.

## 3. System Architecture and Built-in Catalog

To reduce unnecessary typing, Fellowship uses a built-in geographical catalog, while variable accommodation and transport details are entered manually for each trip.

### 3.1 Built-in Reference Catalog (Automated Data)

At startup, the system loads a built-in reference dataset (local JSON/SQLite/CSV files or geographical tables) containing:

* **Locations and geographical hierarchy only:** Continents contain countries, and countries contain cities/places (e.g. `budva` → Montenegro → Europe). Users specify a place name and, if necessary, disambiguate it with a country code, e.g. `budva_me`.

* The catalog **does not contain** prices, accommodation, accommodation tiers, transport options, transport prices, or visa requirements. These details cannot be reliably predefined because they change frequently and depend on the group's travel style and needs.

* **Automatic derivations:**

  * **Seasons from dates:** Seasons (`spring`, `summer`, `autumn`, `winter`) are automatically derived from overlapping availability periods unless explicitly constrained.

  * **Symmetric acquaintances:** If `ana` lists `marko` in `knows`, the relationship is automatically symmetric (`marko` also knows `ana`). A `partner` relationship is treated as a special close relationship that also automatically implies `knows`.

  * **Global settings:** Currency is defined once at the `trip` level and is used when displaying manually entered prices.

### 3.2 User-Defined Trip Details (`trip` Block)

The catalog is used only to resolve geographical relationships. Within the `trip` block, the user enters a description, any applicable visa requirement, available accommodation tiers with prices, and transport options with prices and capacities for each desired place. These details apply only to the specific trip; there are no default prices or price overrides from the catalog.

## 4. Language Syntax (`.fellas`)

A `.fellas` file consists of a global `trip` configuration block, followed by one `person` block for each participant.

### 4.1 `trip` Block and Place Definitions (`place`)

```
trip "Summer 2026" {
    currency eur

    place budva {
        description "A seaside resort on the Montenegrin coast"
        requires_visa schengen

        stays {
            low { price_per_night 15 }
            mid { price_per_night 30 }
            high { price_per_night 60 }
        }

        transports {
            car { price 100 capacity 5 }
            bus { price 40 }
        }
    }

    place brussels {
        requires_visa schengen
        description "The capital of Belgium"
        stays {
            mid { price_per_night 45 }
            high { price_per_night 75 }
        }
        transports {
            flight { price 120 }
        }
    }
}
```

* **`currency`**: Currency code for manually entered prices within the trip (e.g. `eur`, `rsd`, `usd`).

* **`place <name>`**: A reference to a city/place from the geographical catalog. The catalog automatically determines its country and continent.

  * **`description "text"`** *(optional)*: A short description of the place.

  * **`requires_visa <visa_name>`** *(optional)*: Visa requirement for entering the country/place. Since the catalog does not contain visa information, this requirement must be entered manually when applicable. If specified, every group member must hold the required visa.

  * **`stays { ... }`**: A place can have one or more accommodation options. Options are identified by the tiers `low`, `mid`, and `high`; for each tier, the user can enter `price_per_night`, meaning the accommodation price per night. It is not necessary to specify all three tiers.

  * **`transports { ... }`**: Manually specified transport modes and their informational prices. Examples include `car`, `bus`, `flight`, and `train`. For `car`, a `capacity` must also be specified (a maximum of 5 people per car); the price is entered as researched information for the specific trip.

**Important:** Accommodation (`stay`) and transport prices are informational values entered by the user. Fellowship does not retrieve them from the catalog, estimate them, automatically split them among travelers, or use them for automatic budget checks or destination ranking. Actual costs depend on many factors, so researching and assessing them remains the trip organizer's responsibility.

### 4.2 `person` Block

Each participant fills in their own independent block:

```
person ana {
    knows [marko, petar]
    partner marko
    visas [schengen]
    free [
        2026-07-05 .. 2026-07-18,
        2026-08-01 .. 2026-08-10
    ]

    wants budva {
        transport [car, bus]
        with partner
        only_known true
        days 5..10
        stay_tier [mid, high]
        people 2..5
    }

    refuses {
        brussels {
            seasons [winter]
        }
        budva {
            if_going [petar]
        }
    }
}
```

#### Person Attributes

* **`knows [p1, p2, ...]`**: A list of people this participant knows (automatically symmetric).

* **`partner <person>`** *(optional)*: Designates a travel partner (automatically implies `knows`).

* **`visas [v1, v2, ...]`**: A list of valid visas held by the person (e.g. `schengen`, `us`, `uk`).

* **`free [start .. end, ...]`**: One or more inclusive date intervals during which the person is available to travel.

#### `wants` Rules ("Specified = Required, Omitted = Indifferent")

A `wants <place>` block expresses a desire to visit `<place>` and defines conditions for that preference:

* **Indifference rule:** If an attribute inside `wants` is **specified**, every valid proposal for that person must satisfy it. If an attribute is **omitted**, the person has no restriction on that dimension ("they don't mind").

* **Ranges and lists:** Where applicable, values can be a single value, a list `[a, b]`, or an inclusive range `min..max`:

  * `days <integer | min..max>`: Desired trip duration in days (e.g. `days 7` or `days 3..12`).

  * `people <integer | min..max>`: Desired total group size (e.g. `people 2..5` or `people 3..4`).

  * `transport <mode | [modes]>`: Preferred transport mode(s) (e.g. `transport car` or `transport [car, bus]`).

  * `stay_tier <tier | [tiers]>`: Acceptable accommodation tier(s) (`low`, `mid`, `high`). The value is matched against one of the options specified in the place's `stays` block.

  * `seasons <season | [seasons]>`: Preferred seasons (`spring`, `summer`, `autumn`, `winter`).

  * `with partner`: A Boolean flag; if present, the person will only go if their `partner` is also part of the valid group.

  * `only_known <true | false>`: If `true`, the person specifying this condition must know every other member of the resulting subgroup.

#### `refuses` Rules (Hard Veto)

The `refuses` block defines strict rejections (**hard vetoes**):

* **Unconditional place refusal:** `brussels {}` (or `refuses_all [brussels]`) means that the person refuses to visit Brussels under any circumstances.

* **Conditional place refusal:** `place { ... }` rejects a destination **only** when the specified conditions are met:

  * `seasons [winter]`: Refuses the place during winter.

  * `if_going [petar]`: Refuses the place if any of the listed people are in the subgroup.

  * `transport [bus]`: Refuses the place if the selected transport mode is in the specified list.

## 5. Evaluation Semantics and Rules

The evaluation engine generates candidate proposals based on all places mentioned in `wants` blocks and the accommodation options defined for those places. It then examines valid subgroups $G \subseteq P$ (where $|G| \ge 1$, subject to any `people` ranges). Each combination of a place and a selected `stay_tier` represents a separate candidate.

### 5.1 Hard Constraint Filtering (Must Pass)

For a candidate $(\text{Place}, \text{Subgroup } G, \text{Transport}, \text{Date Window}, \text{Duration } D)$ to be valid:

1. **Proposal origin:** At least one member of subgroup $G$ must have a `wants` entry for the proposed place.

2. **Hard vetoes (`refuses`):** No member of subgroup $G$ may have an activated `refuses` rule based on the place, season, transport, or travel companions in $G$.

3. **Visa check:** If the place requires a visa, every member of subgroup $G$ must hold that visa.

4. **Date intersection and duration:**

   * Compute the intersection of the `free` date intervals for all members of subgroup $G$.

   * Let $L$ be the length (in days) of a continuous overlapping availability interval.

   * There must be a valid duration $D$ (satisfying the `days` constraint of every member who specified one) such that $D \le L$. Any $D$-day window within the $L$-day overlap is valid.

5. **Social constraints:**

   * **`only_known true`:** For every member $u \in G$ who specified `only_known true`, every other member $v \in G \setminus \{u\}$ must belong to $u.\text{knows}$. (The other members are not required to know one another unless they also specify `only_known true`.)

   * **`with partner`:** For every member $u \in G$ who specified `with partner`, their partner $p$ must also be in subgroup $G$ (and must independently satisfy all hard constraints). If $p \notin G$, member $u$ cannot participate in this combination.

   * **Group size (`people`):** $|G|$ must fall within the `people` range specified by every member of subgroup $G$ who defined one.

6. **Transport and accommodation tier:**

   * The selected `stay_tier` must exist in the place's `stays` block and must match the preference of every member of subgroup $G$ who specified `stay_tier`.

   * The selected transport must be listed in the place's `transports` block and be allowed by every member of subgroup $G$ who specified a `transport` preference. If transport capacity is specified, the group must fit within the required number of vehicles. For `car`, the capacity is at most 5 people per car.

7. **Informational cost data:**

   * `price_per_night` and transport prices entered in the `place` block may be displayed in the report as information for the organizer.
   * The system does not calculate the total trip cost, per-person cost, or cost distribution among group members.
   * The system does not check `budget` or use prices to rank candidates. The organizer researches and assesses whether the listed prices are acceptable for the group.

### 5.2 Ranking Successful Combinations

All valid combinations are ranked in descending order by **preference satisfaction score**:

1. **Number of active `wants` preferences:** The number of subgroup members who explicitly listed the destination in their `wants` block (as opposed to members who were neutral and simply did not have a `refuses` rule).

2. **Number of satisfied `wants` conditions:** The total number of explicitly specified criteria in `wants` blocks that the subgroup satisfies (e.g. preferred transport, duration range, accommodation tier, group size, and traveling with a partner).

3. **Tie-breaker:** A larger group size $|G|$. Prices are not used for ranking.

### 5.3 Conflict Diagnostics and Unfulfilled Preferences

When a destination or participant fails validation—or when a specific `wants` preference cannot be fulfilled—the system records structured diagnostic reasons:

* **Individual conflicts:** e.g. *"Ana requested `days 7`, but her overlapping availability with Marko is only 5 days."*

* **Triggered hard vetoes (`refuses`):** e.g. *"Ana refused Budva because Petar is in the group (`if_going [petar]`)."*

* **Partner dependency failure:** e.g. *"Ana cannot go to Brussels because `with partner` requires Marko, and Ana refused Brussels."*

* **Visa failures:** e.g. *"Petar does not have the required `schengen` visa."* Prices and budgets are not checked automatically.

* **Unfulfilled `wants` summary:** Lists every participant's `wants` block that did not appear in any valid plan, together with the exact reason (the bottleneck) that prevented it.

## 6. Complete Example (`trip.fellas` and Output Report)

### 6.1 Input File (`trip.fellas`)

```
trip "Summer 2026" {
    currency eur

    place budva {
        description "A seaside resort on the Montenegrin coast"
        stays {
            low { price_per_night 15 }
            mid { price_per_night 30 }
            high { price_per_night 60 }
        }
        transports {
            car { price 100 capacity 5 }
            bus { price 40 }
        }
    }

    place brussels {
        requires_visa schengen
        description "The capital of Belgium"
        stays {
            mid { price_per_night 45 }
            high { price_per_night 75 }
        }
        transports {
            flight { price 120 }
        }
    }
}

person ana {
    knows [marko, petar]
    partner marko
    visas [schengen]
    free [
        2026-07-05 .. 2026-07-18
    ]

    wants budva {
        transport [car, bus]
        with partner
        only_known true
        days 5..10
        stay_tier [mid, high]
        people 2..4
    }

    refuses {
        brussels {}
        budva {
            if_going [petar]
        }
    }
}

person marko {
    knows [ana, petar]
    partner ana
    visas [schengen]
    free [
        2026-07-08 .. 2026-07-22
    ]

    wants budva {
        people 2..4
    }

    wants brussels {
        seasons [summer, winter]
        transport flight
    }
}

person petar {
    knows [ana, marko]
    visas []
    free [
        2026-07-07 .. 2026-07-14
    ]
}
```

### 6.2 Expected Output Report

```
====================================================================
                FELLOWSHIP - TRIP EVALUATION REPORT
====================================================================

[✔] SUCCESSFUL DESTINATIONS (Ranked by Satisfied Preferences)
--------------------------------------------------------------------
1. DESTINATION: Budva (Montenegro, Europe)
   Ranking score: 8 satisfied preferences (2 explicit wants)
   Season: Summer | Accommodation tier: Mid | Transport: Car
   Valid group: [Ana, Marko] (2 people)
   Overlapping availability: 2026-07-08 to 2026-07-18 (11 available days)
   Valid trip duration: 5 to 10 days (e.g. 7 days: 2026-07-08 .. 2026-07-14)

   Informational details entered by the organizer:
   * Mid accommodation: 30 EUR per night
   * Car: 100 EUR, capacity up to 5 people
   * Bus: 40 EUR
   Note: The system does not calculate the total cost or check budgets.

   Why Petar is not in this subgroup:
   - Ana has a hard veto: she refuses Budva if Petar goes (`if_going [petar]`).

--------------------------------------------------------------------
[✘] UNSUCCESSFUL DESTINATIONS AND UNFULFILLED PREFERENCES
--------------------------------------------------------------------
1. DESTINATION: Brussels (Belgium, Europe)
   Status: No valid group combination was found.

   Diagnostics:
   - ANA: Unconditionally refused Brussels (`refuses { brussels {} }`).
   - PETAR: Missing the required visa (`schengen`).
   - MARKO: Wants to visit Brussels, but no valid subgroup of >= 2 people
     can be formed (Ana refused; Petar does not have a `schengen` visa).

2. UNFULFILLED PREFERENCES SUMMARY:
   - Marko's `wants brussels`: Failed because there are not enough eligible
     travel companions (Ana: hard veto; Petar: missing `schengen` visa).
====================================================================
```
