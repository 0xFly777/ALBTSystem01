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
    if hosts != [LOCAL_HOST] or (origins and (len(origins) != 1 or origins[0] not in ALLOWED_ORIGINS)):
        return False
    if not fetch_sites or (len(fetch_sites) == 1 and fetch_sites[0] in LOCAL_FETCH_SITES):
        return True

    # External links may open the public app shell in a top-level tab.
    return (
        request.method == "GET"
        and request.url.path == "/"
        and fetch_sites in (["cross-site"], ["same-site"])
        and request.headers.getlist("sec-fetch-mode") == ["navigate"]
        and request.headers.getlist("sec-fetch-dest") == ["document"]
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
