# Mum's Kindle display
Made by Danielogic.

Draws the sideways Kindle screens: home time and weather (Viewpark), Rotorua (Bay of Plenty, New Zealand) time and weather,
a small to-do list from Google Calendar, and phone notification counts.

## Settings (put these in the hosting service, never in the code)
- DISPLAY_PASSWORD: a long password you make up, at least 12 characters.
- CALENDAR_URL: the "Secret address in iCal format" of the shared Kindle calendar. Treat it like a password.

## Put it online (Render, free plan)
1. Put these files in a private GitHub repository.
2. In Render choose New > Blueprint, pick the repository and fill in the two settings.
3. Open the web address it gives you. Any user name works; use your DISPLAY_PASSWORD.
   The preview page has the same three buttons as the Kindle.

## Good to know
- Weather refreshes every 15 minutes, the calendar about every 3 (Google can take longer to pass changes on).
- The phone link accepts counts only, never names or message text.
- Weather data: Open-Meteo.com (free for non-commercial use). Font: Inter, see fonts/LICENSE.txt.
