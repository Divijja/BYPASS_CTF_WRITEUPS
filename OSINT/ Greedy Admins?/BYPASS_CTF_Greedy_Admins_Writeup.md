# BYPASS_CTF -- Greedy Admins?

## Challenge Details

-   **Challenge:** Greedy Admins?
-   **Category:** OSINT / QR-code analysis
-   **Points:** 150
-   **Flag format:** `BYPASS_CTF{...}`

## Investigation

### 1. Inspecting the challenge image

The challenge image showed a QR code displayed on a storefront. Above
the QR code, the following payment-address-like text was visible:

``` text
singh.make.me.richh@fam
```

The challenge description repeatedly referred to traders, payment,
giving money, and a username. This suggested that the QR code and the
text displayed with it were relevant to the puzzle.

The wording also warned that money would not be refunded, so there was
no reason to make an actual payment.

### 2. Understanding the username clue

The key part of the description was:

> The username must not be ignored, yet the owner of this one would
> rather you forgot the part of him that was handed down from his
> family...

The visible username was:

``` text
singh.make.me.richh
```

The clue about the part handed down from the owner's family points to
the surname `singh`.

Removing that family name leaves:

``` text
make.me.richh
```

### 3. Keeping the payment handle

The text shown with the QR code ended in:

``` text
@fam
```

The challenge says to take away only what the owner asks to be
forgotten, and to add nothing or change nothing. Therefore, the
remaining username is combined with the original handle without altering
it:

``` text
make.me.richh@fam
```

### 4. Constructing the flag

Using the required flag format gives the following candidate:

``` text
BYPASS_CTF{make.me.richh@fam}
```

**Note:** This write-up records the flag derived from the clues. The
candidate should be marked as confirmed only after the CTF platform
accepts it.

## Key Clues

-   **"What you give is yours to choose"** -- points towards a payment
    or donation.
-   **"A screen is not only a window. Ask what it is made of."** --
    encourages inspecting the QR code and the information displayed with
    it.
-   **"The username must not be ignored"** -- directs attention to the
    username in the payment address.
-   **"The part ... handed down from his family"** -- indicates removing
    the surname `singh`.
-   **"Add nothing, change nothing, take away only what he asks to be
    forgotten."** -- preserve the rest of the username and handle
    exactly.

## Techniques Used

-   Visual inspection of the challenge image
-   QR-code / payment-address clue analysis
-   Username interpretation
-   Riddle and string manipulation

## Key Learning

Not every payment-themed QR code in a CTF requires an actual
transaction. The challenge description itself provided the important
instructions: inspect the information already visible, identify the
family name, and remove only that part while preserving the rest of the
string.
