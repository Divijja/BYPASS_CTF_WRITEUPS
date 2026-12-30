# BYPASS_CTF -- Geolocation / Plus Code

## Challenge Overview

The challenge provided an image containing a location-related clue. The
objective was to identify the location and use the relevant code to
construct the flag.

## Investigation

### 1. Image analysis with Google Lens

I downloaded the challenge file and inspected the image using Google
Lens. The visual search helped narrow down the possible location to the
area around the **Army Institute of Technology (AIT), Dighi, Pune**.

My initial guess was that the image might have been taken around
**Magazine Chowk**, near AIT. However, I could not confirm the exact
location from the image alone.

### 2. Investigating the code

The clue contained the string `4G+Q2`. At first, I assumed it might be a
PIN code, but I could not find a matching postal code for the suspected
area.

Instead of treating it as a postal code, I searched for other types of
codes used to identify places on maps. This led me to **Google Plus
Codes**, also known as **Open Location Codes**.

### 3. Identifying the Plus Code

After learning how Plus Codes work, I explored codes associated with AIT
and nearby places in Pune. I found the relevant code:

-   Full Plus Code: `7JCMJV4G+Q2`
-   Short Plus Code: `JV4G+Q2`
-   Location: Army Institute of Technology (AIT), Dighi, Pune

The short code matched the location clue and provided the missing
connection.

### 4. Flag submission

I submitted the short Plus Code in the expected flag format, and the
challenge accepted it.

**Flag:**

``` text
BYPASS_CTF{JV4G+Q2}
```

## Tools and Techniques Used

-   Google Lens -- visual search and initial location identification
-   Google Maps -- exploring the suspected area and nearby locations
-   Google Plus Codes / Open Location Code -- understanding and
    identifying the location code
-   Geolocation OSINT -- narrowing down a location using visual clues
    and map references

## Key Learning

The main challenge was recognising that `4G+Q2` was part of a Google
Plus Code rather than a PIN code. This investigation showed how visual
search, geographical reasoning, and knowledge of location-reference
systems can be combined to solve a geolocation OSINT challenge.

A short Plus Code needs its locality context to resolve to a specific
location. In this case, `JV4G+Q2` was interpreted in the Pune area,
corresponding to the full code `7JCMJV4G+Q2`.
