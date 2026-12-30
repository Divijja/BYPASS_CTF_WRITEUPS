# The Forgotten Supply Cache (150 pts)

**Category:** OSINT / Geolocation
**Author:** 4N5H-007
**Flag:** `BYPASS_CTF{7_eleven}`

## Challenge
We get one surveillance frame with a storefront sign pixelated out. The supplies are hidden directly across the street from that storefront, and the flag is the name of the store there.

## 1. Clues in the image
- A **Pret A Manger** next to a subway entrance with green globe lamps, so this is New York (the NYPD vehicles agree).
- A yellow **"Two Way Traffic Ahead"** sign.
- A building with stainless steel columns and white marble panels, and a cream stone building across the side street.
- After enlarging the image, the number **44** above the door next to the hidden sign, with a health grade "A" beside it.

## 2. Finding the location
A Google Lens search recognised the Pret and the traffic sign but not the block. Checking current Pret branches didn't give a match either, so I suspected this one had closed.

I used Overpass to search OpenStreetMap as it was in 2019 for Pret shops within 40 m of a subway entrance:

```
[out:json][timeout:90][date:"2019-09-01T00:00:00Z"];
node["railway"="subway_entrance"](40.69,-74.03,40.78,-73.95)->.s;
nwr(around.s:40)["name"~"Pret A|^Pret$",i];
out center tags;
```

One result was at **40.71322, -74.00953**, at Church Street and Park Place in Lower Manhattan.

## 3. Confirming in Street View
Church Street showed the same cream stone building as the frame. Moving onto Park Place (about 40.71341, -74.00958) and facing south-southwest gave the same scene: the Pret, the subway entrance, the NYPD vehicles and the door with 44.

The sign is readable there: the hidden store is **Salad Box, 44 Park Place**.

## 4. Looking across the street
Turning 180 degrees shows a **7-Eleven** (110 Church Street) and a UPS Store, with a service entrance between them. The 7-Eleven is the answer.

## Flag
```
BYPASS_CTF{7_eleven}
```

## Takeaways
- Small details such as a door number can confirm a location.
- If a business in an old image can't be found, search historical map data, not only current listings.
