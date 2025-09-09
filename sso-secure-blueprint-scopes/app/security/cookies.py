from fastapi import Response

def set_cookie(resp: Response, name: str, value: str, minutes: int, samesite: str = "Lax", httponly: bool = True):
    resp.set_cookie(
        key=name,
        value=value,
        max_age=minutes * 60,
        httponly=httponly,
        secure=True,
        samesite=samesite,
        path="/",
    )

def delete_cookie(resp: Response, name: str):
    resp.delete_cookie(name, path="/")
