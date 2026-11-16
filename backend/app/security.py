import secrets

from fastapi import HTTPException, Request

from .config import HOST, PORT

LOCAL_HOST = f"{HOST}:{PORT}"
ALLOWED_ORIGINS = frozenset((f"http://{LOCAL_HOST}", f"http://{HOST}:5173"))
LOCAL_FETCH_SITES = frozenset(("same-origin", "none"))


def is_local_request(request: Request) -> bool:
    if request.client is None or request.client.host != HOST:
        return False

    hosts = request.headers.getlist("host")
    origins = request.headers.getlist("origin")
    fetch_sites = request.headers.getlist("sec-fetch-site")
    return (
        hosts == [LOCAL_HOST]
        and (not origins or (len(origins) == 1 and origins[0] in ALLOWED_ORIGINS))
        and (not fetch_sites or (len(fetch_sites) == 1 and fetch_sites[0] in LOCAL_FETCH_SITES))
    )


def require_session(request: Request) -> None:
    credentials = request.headers.getlist("authorization")
    if len(credentials) == 1:
        scheme, _, token = credentials[0].partition(" ")
        if scheme.lower() == "bearer" and secrets.compare_digest(
            token.encode("utf-8"), request.app.state.session_token.encode("ascii")
        ):
            return
    raise HTTPException(401, "session_required", headers={"WWW-Authenticate": "Bearer"})
