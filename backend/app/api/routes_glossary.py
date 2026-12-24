from fastapi import APIRouter

from ..services.glossary import load_terms
from .errors import ApiError

router = APIRouter(prefix="/glossary", tags=["glossary"])


@router.get("")
def list_terms():
    return {
        "items": [
            t.model_dump() for t in sorted(load_terms().values(), key=lambda t: t.title.lower())
        ]
    }


@router.get("/{key}")
def get_term(key: str):
    term = load_terms().get(key)
    if term is None:
        raise ApiError(404, "not_found", f"No glossary term {key!r}.")
    return term.model_dump()
