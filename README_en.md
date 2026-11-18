# Fellowship: A Domain-Specific Language for Group Trip Planning

## 1. Motivation

Over the past 4 to 5 years of university life and numerous trips with various groups of friends, we have consistently faced the exact same organizational challenge: planning a group trip always turns into an exhausting and chaotic debate. Reconciling free dates, financial budgets, destination preferences, personal friction, visa regimes, and social conditions ("I'm going only if X goes, but not with Y") through unorganized chat messages is nearly impossible to boil down into a common denominator without leaving someone unsatisfied. As we approach graduation and enter the professional world, free time is scarcer, and schedule discrepancies are growing, making organization even harder.

This project stems from the need to eliminate that chaos. Instead of endless arguments, we need a tool that allows everyone to clearly define their conditions, while the computer automatically and flawlessly finds the intersection of all desires — or precisely explains why a consensus cannot be reached at the moment.

## 2. Core Concept

**Fellowship** is a domain-specific language (`textX`) that replaces chaotic chat negotiations with a single `.fellas` configuration file. Through declarative syntax, users define destination costs, available dates, visas, social connections, and personal preferences (such as preferred transport, trip duration, and company).

The language engine automatically combines and checks all conditions for every participant, returning clear results: all viable travel plans with cost calculations, or precise diagnostics explaining why a consensus was not reached for certain destinations.

## 3. Example Input (`trip.fellas`)

```
// --- 1. Location Hierarchy ---
budva is in montenegro
montenegro is in europe

brussels is in belgium
belgium is in europe

// --- 2. Destination Details & Costs ---
budva {
    type vacation
    duration allowed from 1 to 14 days
    transport bus, car
    apartman price 15 eur per person per day
    bus price 40 eur per person
    car price 25 eur per person
}

brussels {
    type adventure
    duration allowed from 3 to 10 days
    transport flight
    requires visa schengen
    apartman price 45 eur per person per day
    flight price 120 eur per person
}

// --- 3. People, Social Graphs & Visas ---
ana knows marko
marko knows petar

ana partner marko
ana has visa schengen
marko has visa schengen

// Free date ranges
ana free from 2026-07-05 to 2026-07-18
marko free from 2026-07-08 to 2026-07-22
petar free from 2026-07-07 to 2026-07-14

// --- 4. Contextual Preferences & Constraints ---
ana max budget 400 eur
ana wants only known people
ana wants budva in summer with partner by car for 7 days
ana refuses brussels

marko max budget 500 eur
marko wants budva in summer max 4 people
marko wants brussels in summer, winter

```

## 4. Expected Output (Program Report)

```
====================================================================
                FELLOWSHIP - TRIP EVALUATION REPORT
====================================================================

[✔] SUCCESSFUL DESTINATIONS (Viable Combinations)
--------------------------------------------------------------------
1. DESTINATION: Budva (Montenegro, Europe)
   Season: Summer | Type: Vacation | Transport: Car
   Valid Group: [Ana, Marko] (2 people)
   Overlapping Free Dates: 2026-07-08 to 2026-07-18
   Selected Duration: 7 days
   
   Cost Breakdown:
   * Accommodation (7 days × 15€ × 2 people) = 210 EUR
   * Transport (Car: 25€ × 2 people)         =  50 EUR
   * Total Price: 260 EUR (130 EUR per person) -> Below individual budgets!

   Why this passed:
   - Ana and Marko are partners (satisfies Ana's "with partner" constraint).
   - Everyone in the group mutually knows each other ("only known people").
   - Total cost per person (130€) fits well within Ana's (400€) and Marko's (500€) budgets.

--------------------------------------------------------------------
[✘] FAILED DESTINATIONS (Why they failed)
--------------------------------------------------------------------
1. DESTINATION: Brussels (Belgium, Europe)
   Status: No valid group combination found.
   
   Participant Breakdown:
   - ANA: Explicitly refused Brussels ("ana refuses brussels").
   - MARKO: Wants Brussels, but the only supported transport is "flight" while Marko's constraints or partner availability cannot be met alongside other members.
====================================================================

```