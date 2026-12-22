"""The sample project, and the answers a language model might give about it.

The answers are written by hand, so demos and end-to-end tests need no API key, cost nothing
and are the same every time. They still pass through the app's own checks: each quote has to
be found in the sample project before it is shown as confirmed.
"""

from pathlib import Path

from app.services.ai.schemas import (
    RawCitation,
    RawDecision,
    RawFileExplanation,
    RawFinding,
    RawImprovement,
    RawKeySymbol,
    RawOverview,
    RawReport,
    RawSection,
    RawTechnologies,
    RawTechnology,
)
from app.services.interview.schemas import RawQuestion, RawQuestions
from app.services.mock.schemas import RawClaim, RawGrade
from app.services.rag.schemas import RawChatAnswer
from tests.fakes import FakeLLM

SAMPLE_DIR = Path(__file__).parent / "sample_project"
SAMPLE_URL = "https://github.com/lending-desk-demo/lending-desk"

RULES = "desk/reservations.py"
API = "desk/main.py"


def sample_files() -> dict[str, str]:
    return {
        path.relative_to(SAMPLE_DIR).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted(SAMPLE_DIR.rglob("*"))
        if path.is_file() and "__pycache__" not in path.parts
    }


def cite(path: str, quote: str) -> RawCitation:
    """A citation of the line that contains this text."""
    lines = (SAMPLE_DIR / path).read_text(encoding="utf-8").splitlines()
    line = next(number for number, text in enumerate(lines, start=1) if quote in text)
    return RawCitation(path=path, start_line=line, end_line=line, quote=quote)


def finding(statement: str, *citations: RawCitation) -> RawFinding:
    return RawFinding(statement=statement, citations=list(citations))


LOCK = cite(RULES, "with_for_update()")
OVERLAP = cite(RULES, "Reservation.start <= end")
CONFLICT = cite(API, "raise HTTPException(status_code=409")
FASTAPI = cite(API, 'app = FastAPI(title="Lending Desk")')
VERIFY = cite("desk/members.py", "hasher.verify(member.password_hash")
SESSION = cite("desk/database.py", "with Session(engine) as session:")
LIMIT = cite(RULES, "MAX_DAYS = 14")


def _section(key: str, summary: str, *findings: RawFinding) -> RawSection:
    return RawSection(key=key, summary=summary, determined=bool(findings), findings=list(findings))


OVERVIEW = RawOverview(
    sections=[
        _section(
            "purpose",
            "Lending Desk lets neighbours reserve each other's tools for a few days.",
            finding("A reservation can last at most 14 days.", LIMIT),
        ),
        _section(
            "problem",
            "Without a shared calendar, two people can expect the same tool on the same day.",
            finding("Reservations that overlap are refused.", OVERLAP),
        ),
        _section(
            "technologies",
            "A FastAPI backend with SQLAlchemy, and a small React page.",
            finding("The API is a FastAPI application.", FASTAPI),
        ),
        _section(
            "architecture",
            "Routes stay thin and call a module that holds the reservation rules.",
            finding("The route turns a rule violation into a 409 response.", CONFLICT),
        ),
        _section(
            "frontend",
            "One form that sends the chosen dates and shows the result.",
            finding(
                "A conflict is explained in plain words.",
                cite("web/src/api.ts", "if (response.status === 409)"),
            ),
        ),
        _section(
            "backend",
            "Three modules: routes, reservation rules and the logged-in member.",
            finding("Passwords are checked with Argon2.", VERIFY),
        ),
        _section(
            "data",
            "Members, tools and reservations live in PostgreSQL.",
            finding("Each request gets its own database session.", SESSION),
        ),
        _section(
            "modules",
            "desk/reservations.py is the file to read first.",
            finding("It locks the tool before looking for an overlap.", LOCK),
        ),
        _section(
            "running",
            "The API starts with uvicorn.",
            finding("The README gives the command.", cite("README.md", "uvicorn desk.main:app")),
        ),
        _section("decisions", "The files do not say how the app is deployed."),
    ]
)

TECHNOLOGIES = RawTechnologies(
    technologies=[
        RawTechnology(
            name=name,
            what_it_is=what,
            plausible_reason=reason,
            advantages=advantages,
            alternatives=alternatives,
            trade_offs=trade_offs,
        )
        for name, what, reason, advantages, alternatives, trade_offs in [
            (
                "FastAPI",
                "A Python web framework built on type hints.",
                "The API is small and its inputs are typed.",
                ["Validates input from type hints", "Generates interactive documentation"],
                ["Flask", "Django"],
                ["Fewer built-in parts than Django"],
            ),
            (
                "SQLAlchemy",
                "A Python toolkit for working with SQL databases.",
                "The overlap check needs a precise query and a row lock.",
                ["Full control over SQL", "Works with many databases"],
                ["Django ORM", "Plain SQL"],
                ["Takes time to learn"],
            ),
            (
                "React",
                "A library for building user interfaces from components.",
                "The form keeps a little state between inputs.",
                ["Large ecosystem"],
                ["Vue", "Svelte"],
                ["Needs a build step"],
            ),
        ]
    ]
)

REPORT = RawReport(
    pitch="I built a small web app that lets neighbours lend tools to each other. The interesting "
    "part is that two people can never reserve the same tool for the same day, even when they "
    "press the button at the same moment.",
    problem="A shared list of tools does not stop double bookings. The app does.",
    walkthrough=[
        finding(
            "The form sends the dates to the API.",
            cite("web/src/ReserveForm.tsx", "await reserve(toolId, start, end)"),
        ),
        finding("The API works out who is asking and checks the password.", VERIFY),
        finding("The tool is locked, then overlapping reservations are looked up.", LOCK, OVERLAP),
        finding("An overlap becomes a 409 response the page can explain.", CONFLICT),
    ],
    decisions=[
        RawDecision(
            decision="The tool row is locked while a reservation is made.",
            citations=[LOCK],
            alternatives=["An exclusion constraint in PostgreSQL", "Retrying after a conflict"],
            trade_offs=["Reservations for one tool are handled one at a time"],
        ),
        RawDecision(
            decision="The rules live outside the routes.",
            citations=[cite(API, "return reservations.reserve(")],
            alternatives=["Putting the checks in the route"],
            trade_offs=["One more file to open"],
        ),
    ],
    highlights=[
        finding("The overlap test is two comparisons instead of a list of cases.", OVERLAP),
        finding("The app sends a reminder the day before."),
    ],
    improvements=[
        RawImprovement(
            idea="Add a login session",
            reason="Basic authentication sends the password with every request.",
        ),
        RawImprovement(
            idea="Return 422 for bad dates",
            reason="The ValueError for a period that is too long is not handled by the route.",
        ),
    ],
)

FILE_EXPLANATION = RawFileExplanation(
    purpose="Holds the rules for reserving a tool: how long, and never two at once.",
    determined=True,
    inputs_outputs="Takes a database session, a tool, a member and two dates. Returns the saved "
    "reservation or raises AlreadyReserved.",
    findings=[
        finding("The tool is locked before the check.", LOCK),
        finding("A reservation lasts at most 14 days.", LIMIT),
    ],
    key_symbols=[
        RawKeySymbol(name="reserve", explanation="Checks the rules and saves the reservation."),
        RawKeySymbol(name="overlapping", explanation="Finds a reservation in the same period."),
        RawKeySymbol(name="upcoming", explanation="Lists reservations that have not ended."),
    ],
)


def _question(
    text: str, category: str, difficulty: str, why: str, *points: RawFinding
) -> RawQuestion:
    return RawQuestion(
        question=text,
        category=category,
        difficulty=difficulty,
        why_asked=why,
        answer_points=list(points),
        follow_ups=["What would you change if thousands of people used it?"],
    )


QUESTIONS = RawQuestions(
    questions=[
        _question(
            "How do you stop two people from reserving the same tool at the same moment?",
            "implementation",
            "advanced",
            "Checks that you understand race conditions.",
            finding("The tool row is locked with SELECT ... FOR UPDATE.", LOCK),
            finding("The overlap is checked while the lock is held.", OVERLAP),
        ),
        _question(
            "How does the app decide whether two reservations overlap?",
            "implementation",
            "basic",
            "Checks that you can explain the central rule simply.",
            finding("Each period must start before the other one ends.", OVERLAP),
        ),
        _question(
            "Why are the reservation rules in their own module?",
            "architecture",
            "intermediate",
            "Looks for a reason beyond tidiness.",
            finding(
                "The route only calls the rules, so they can be tested without HTTP.",
                cite(API, "return reservations.reserve("),
            ),
        ),
        _question(
            "How are passwords stored and checked?",
            "security",
            "basic",
            "Checks basic security knowledge.",
            finding("Only an Argon2 hash is stored; the password is verified against it.", VERIFY),
        ),
        _question(
            "What happens in the page when a reservation is refused?",
            "architecture",
            "intermediate",
            "Checks that you can follow an error from the database to the screen.",
            finding("The API answers 409 and the page shows its own message.", CONFLICT),
        ),
    ]
)

CHAT_ANSWER = RawChatAnswer(
    answerable=True,
    answer="The tool's row is locked first, so a second request has to wait [1]. While the lock is "
    "held, the code looks for a reservation in the same period [2]. If there is one, the API "
    "answers with status 409 [3].",
    citations=[LOCK, OVERLAP, CONFLICT],
)

GRADE = RawGrade(
    score=3,
    summary="You explained the lock well. Say what the second person sees, too.",
    strengths=["Named the race condition", "Explained why the check comes after the lock"],
    gaps=["Did not mention the 409 response"],
    claims=[
        RawClaim(claim="The row is locked first.", verdict="supported", citations=[LOCK]),
        RawClaim(claim="Reservations can last a month.", verdict="contradicted", citations=[LIMIT]),
    ],
    covered_points=[1],
    follow_up="",
)


def scripted_model() -> FakeLLM:
    model = FakeLLM()
    model.model = "sample-answers"
    for answer in (
        OVERVIEW,
        TECHNOLOGIES,
        REPORT,
        FILE_EXPLANATION,
        QUESTIONS,
        CHAT_ANSWER,
        GRADE,
    ):
        model.respond(type(answer), answer)
    return model
