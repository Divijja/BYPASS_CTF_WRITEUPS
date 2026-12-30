# BYPASS_CTF -- Left Behind

## Challenge Details

-   **Event:** BYPASS CTF (organised by ISDF Club, Army Institute of
    Technology, Pune)
-   **Challenge:** Left Behind
-   **Category:** OSINT / GeoINT
-   **Points:** 250
-   **Author:** Jack Sparrow
-   **Flag format:** `BYPASS_CTF{oldname_DDMMYYYY}`

## Challenge Description

> You are standing on the wrong road. The name on that board is a
> doorway, not a destination, and the door is shut. But doors open for
> those who know which last letter to change.
>
> Where the new name leads, travellers once knew the place by another
> name, short and rustic, spoken by grandfathers who never saw the new
> sign. Someone with a stamp and a signature decided it should no longer
> be called that and changed.
>
> Flag format: `BYPASS_CTF{oldname_DDMMYYYY}`
>
> Don't forget the state where the organising club is based.

## Step-by-Step Solution

### 1. Visual Geolocation and Organiser Context

I started by examining the challenge image, which showed a green hill
ridge overlooking an urban area at dusk.

Reverse-searching and analysing the landscape identified the viewpoint
as **Dighi Hills View Point (Dattagad)** in Dighi, Pimpri-Chinchwad,
Pune, Maharashtra.

-   **Coordinates:** `18.61695° N, 73.89625° E`
-   The photograph looks southwest towards residential high-rises along
    Dighi--Alandi Road and Vishrantwadi.

The challenge also says:

> Don't forget the state where the organising club is based.

BYPASS CTF is hosted by the **Information Security & Digital Forensics
(ISDF) Club** at the **Army Institute of Technology (AIT), Pune**, which
is located beside Dighi Hills. This reinforced the Maharashtra
connection.

### 2. Decoding the "Shut Door" and Last-Letter Clue

The description says that the name on the board is a doorway rather than
the destination, and that the final letter must be changed.

The write-up associates this clue with the closed local access gates to
Dighi Hills (Dattagad). Taking the place name associated with the closed
hill entrance or road, **Dighi**, and changing its last letter leads
towards nearby localities in Maharashtra and the renamed place
referenced by the next clue.

### 3. Identifying the Renamed Place in Maharashtra

The second paragraph points to a place in Maharashtra that had a short,
traditional name before being officially renamed.

The place identified was **Velhe taluka** in Pune district.

-   **Old name:** Velhe
-   **New name:** Rajgad

The renaming was described as being in honour of **Rajgad Fort**, the
former capital of the Maratha Empire.

The clue about someone making the change "with a stamp and a signature"
points towards an official government renaming rather than an informal
or locally used name change.

### 4. Finding the Official Renaming Date

The final part was to identify the date of the official renaming and
format it as `DDMMYYYY`.

According to the government-record information used in the original
investigation, Maharashtra Revenue Minister Chandrashekhar Bawankule
announced the gazetted renaming of Velhe taluka to Rajgad on **21 August
2025**, under the Maharashtra Land Revenue Code, 1966.

Converting the date to the required format:

``` text
21 August 2025 → 21082025
```

## Final Flag

Combining the lowercase former name with the renaming date gives:

``` text
BYPASS_CTF{velhe_21082025}
```

## Key Clues

-   **"The name on that board is a doorway, not a destination"** --
    directs attention to the place name associated with the hill
    entrance.
-   **"Change which last letter"** -- indicates a last-letter wordplay
    step.
-   **"Short and rustic, spoken by grandfathers"** -- hints at the
    older, traditional name of the renamed place.
-   **"Someone with a stamp and a signature"** -- points to an official
    government renaming.
-   **"Don't forget the state"** -- establishes Maharashtra as the
    relevant state through the organising club's location.

## Tools and Techniques Used

-   Reverse image search
-   Visual geolocation
-   Geographic and landmark research
-   Locality and regional-history research
-   Government renaming-date research
-   Wordplay and clue interpretation

## Key Learning

This challenge combined visual geolocation with regional history.
Identifying the hill viewpoint helped establish the geographical
context, while the wording of the challenge led to a historically
renamed place. The final step was to find the official renaming date and
combine it with the former name in the required flag format.
