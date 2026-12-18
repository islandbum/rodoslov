"""Local stdio MCP. No browser, private directory or account access."""
from typing import Literal
from mcp.server.fastmcp import FastMCP
from engine.routes import plan, ROOT
from engine.voices import welcome
from engine.reading import inspect_volume, birth_window

server = FastMCP("Rodoslov", instructions=(
    "When the user says 'start the search' / 'запусти поиск' (any language) or starts a new genealogy case, call start_family in the user's language. "
    "Show the author's greeting first, then ask only missing questions. "
    "Translate plans and explanations into the user's language. Never request account secrets."))


@server.tool()
def start_family(language: str = "ru") -> str:
    """Return Max's welcome and intake. ISO language code, e.g. ru, kk, uk, ro."""
    return welcome(language)


@server.prompt()
def rodoslov(language: str = "ru") -> str:
    """Begin a family investigation with the full research instructions."""
    return ("Use this greeting and only unanswered questions in the user's language.\n"
            + welcome(language) + "\n" + guide("skill"))


@server.tool()
def archive_plan(place: str, year: int | None = None,
                 event: Literal["birth", "marriage", "death", "household", "move", "military"] = "birth") -> dict:
    """Local suggestions by place, year and event. Use place names only. Verify custody and access."""
    return plan(place, year, event)


@server.tool()
def age_to_birth(at: str, age: int, unit: Literal["months", "years"] = "years") -> dict:
    """Estimate a birth interval given a date YYYY-MM-DD and completed years or months."""
    return birth_window(at, age, unit)


@server.tool()
def reading_check(volume: dict) -> dict:
    """Review one anonymized volume from the case format documented in guide('tools')."""
    errors, pending = inspect_volume(volume)
    return {"issues": errors, "reread": pending}


@server.tool()
def guide(section: Literal["skill", "field", "tools", "routes", "archives"]) -> str:
    """Read the research workflow, field notes, JSON instructions or archive directory."""
    file = {"skill": "SKILL.md", "field": "guides/field.md", "tools": "guides/tools.md",
            "routes": "guides/routes.md", "archives": "guides/archives.tsv"}[section]
    return (ROOT / file).read_text(encoding="utf8")


if __name__ == "__main__":
    server.run(transport="stdio")
