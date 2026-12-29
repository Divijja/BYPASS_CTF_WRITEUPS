# Build Games — IDOR Writeup

**Challenge:** Build Games (web, 100 pts)
**Flag:** `BYPASS_CTF{1d0r_pl4y3r_l0ck3r_1d_sw4p}`

## Recon

The challenge gave a demo account (`priya` / `priya123`) for a browser arcade at `http://20.207.193.56:8081`. Signed in and landed on `/arcade` — a dashboard with a few embedded games, a "log a score" form (explicitly honour-system, no validation), and a live leaderboard.

## Finding the bug

Clicked "My player card", which navigated to:

```
/player/8
```

The page showed my profile — username, join date, high score — plus a "🔒 Private vault" section. For my own account it just said "Private locker for priya — nothing shared here."

The URL pattern (`/player/<id>`) was the tell: the id is just an incrementing integer, and nothing on the page or in the request suggested it was checked against the logged-in session. Classic IDOR (Insecure Direct Object Reference) — the vault is "private" by convention only, not by access control.

## Exploit

Just edited the URL to walk other player IDs:

```
/player/1
```

This returned a different user entirely — `BuildGamesStaff` (marked `staff`, id 1, presumably the first account created) — and their private vault wasn't empty:

```
Staff arcade master code: BYPASS_CTF{1d0r_pl4y3r_l0ck3r_1d_sw4p}
```

No auth bypass, no injection needed — just an authenticated user swapping the object ID in the URL to view another account's "private" data.

## Root cause

`/player/<id>` renders whatever profile matches `<id>` without verifying the requester owns that id (or has a role entitled to view it). Fix would be a server-side authorization check: either scope the vault section to `request.user.id == id`, or require an explicit role check for staff-only fields before rendering them.
