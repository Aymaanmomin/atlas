from fastapi import Response

# End-of-day data changes once a night: let Vercel's CDN serve it for an hour, and serve a stale
# copy for up to a day while it refreshes in the background.
EOD_CACHE_CONTROL = "public, s-maxage=3600, stale-while-revalidate=86400"


def cache_eod(response: Response) -> None:
    response.headers["Cache-Control"] = EOD_CACHE_CONTROL
