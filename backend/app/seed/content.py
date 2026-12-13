"""Institute profile, news and academic calendar for the public site.

Everything here is sample content for this deployment. An institute replaces it from the admin
console (Institute site) or by editing this file before the first start.
"""
from __future__ import annotations

from datetime import date

PROFILE = {
    "name": "Campus OS Institute of Technology",
    "short": "COIT",
    "motto": "Learning that works in the world",
    "city": "Nagpur, Maharashtra",
    "established": 1962,
    "campus_acres": 790,
    "about": ("A residential, IIT-style technical institute with four engineering departments, "
              "a research park and a teaching hospital partnership. Admission to the B.Tech programmes "
              "is through JEE (Advanced) and JoSAA counselling; postgraduate admission is through GATE and JAM."),
    "facts": [
        {"label": "Students", "value": "6,480"},
        {"label": "Faculty", "value": "412"},
        {"label": "Campus", "value": "790 acres"},
        {"label": "Hostels", "value": "14"},
    ],
    "rankings": [
        {"name": "NIRF Engineering", "year": 2026, "rank": "14"},
        {"name": "NIRF Overall", "year": 2026, "rank": "22"},
        {"name": "QS World University Rankings", "year": 2027, "rank": "318"},
        {"name": "THE Asia University Rankings", "year": 2026, "rank": "141"},
    ],
    "accreditation": "NAAC A++ · NBA accredited B.Tech programmes",
    "note": "Institute details, rankings and news on this site are sample content for this deployment.",
}

NEWS = [
    ("End-semester examination timetable released", "academics", date(2026, 12, 9), True,
     "End-semester examinations for Semester I, 2026-27 run from 14 to 21 December. Seating plans go up on the notice board 48 hours before each paper.",
     "The Academic Section has released the end-semester timetable. Papers are held in two slots, 9:30 am and 2:30 pm. "
     "Students with clashes must write to the Dean of Academics by 12 December. Bring your institute ID card to every paper."),
    ("Phase 1 placements close with 412 offers", "placements", date(2026, 12, 6), False,
     "The first phase of campus placements ended with 412 full-time offers from 118 organisations; the median CTC rose 9% over last year.",
     "Core engineering roles made up 46% of offers this year, up from 39%. Phase 2 opens on 11 January."),
    ("Chemical Engineering lab receives ₹4.2 crore grant for green hydrogen catalysts", "research", date(2026, 12, 3), False,
     "Prof. Ananya Rao's Catalysis and Reaction Engineering Lab will build a pilot electrolyser test bench over three years.",
     "The grant funds two postdoctoral fellows and four B.Tech research internships each year. Interested students can apply through Opportunities."),
    ("Institute team finishes second at the Inter-Institute Sports Meet", "sports", date(2026, 11, 29), False,
     "Gold in athletics and basketball, silver in table tennis: the contingent's best finish in six years.",
     "The 112-member contingent won 7 golds, 5 silvers and 9 bronzes. Medal winners receive points in the campus score."),
    ("Registration for Semester II, 2026-27 opens on 28 December", "academics", date(2026, 11, 26), False,
     "Pre-registration runs online from 28 December to 1 January. Late registration carries a fee of ₹2,000.",
     "Check prerequisites on each course page before you register. Adviser approval is required for overloads above 24 credits."),
    ("Annual cultural festival dates announced", "culture", date(2026, 11, 20), False,
     "The festival returns from 12 to 15 February with a theatre competition, a battle of bands and the literary arts week.",
     "Clubs can register events until 10 January. Volunteers earn leadership points for core team roles."),
    ("Central library extends reading-hall hours for exams", "campus", date(2026, 11, 18), False,
     "The reading hall stays open 24 hours from 1 to 22 December; the stacks close at midnight.", ""),
    ("Hackathon on campus mobility draws 640 participants", "research", date(2026, 11, 10), False,
     "Forty-eight teams built tools for shuttle tracking, cycle sharing and accessible routes across the campus.",
     "The winning team's live shuttle tracker will be piloted on the campus app next semester."),
]

# (academic_year, semester, kind, title, start, end)
CALENDAR = [
    ("2026-27", "Semester I", "registration", "Registration and orientation for first-year students", date(2026, 7, 20), date(2026, 7, 23)),
    ("2026-27", "Semester I", "teaching", "Classes begin", date(2026, 7, 27), None),
    ("2026-27", "Semester I", "deadline", "Last date to add or drop courses", date(2026, 8, 7), None),
    ("2026-27", "Semester I", "holiday", "Independence Day", date(2026, 8, 15), None),
    ("2026-27", "Semester I", "holiday", "Janmashtami", date(2026, 9, 4), None),
    ("2026-27", "Semester I", "exam", "Mid-semester examinations", date(2026, 9, 21), date(2026, 9, 26)),
    ("2026-27", "Semester I", "holiday", "Gandhi Jayanti", date(2026, 10, 2), None),
    ("2026-27", "Semester I", "break", "Mid-semester break (Dussehra)", date(2026, 10, 17), date(2026, 10, 21)),
    ("2026-27", "Semester I", "deadline", "Last date to withdraw from a course", date(2026, 10, 23), None),
    ("2026-27", "Semester I", "holiday", "Diwali", date(2026, 11, 8), None),
    ("2026-27", "Semester I", "holiday", "Guru Nanak Jayanti", date(2026, 11, 24), None),
    ("2026-27", "Semester I", "teaching", "Last day of classes", date(2026, 12, 11), None),
    ("2026-27", "Semester I", "exam", "End-semester examinations", date(2026, 12, 14), date(2026, 12, 21)),
    ("2026-27", "Semester I", "deadline", "Grades due from instructors", date(2026, 12, 26), None),
    ("2026-27", "Semester I", "break", "Winter break", date(2026, 12, 22), date(2027, 1, 3)),
    ("2026-27", "Semester I", "holiday", "Christmas", date(2026, 12, 25), None),
    ("2026-27", "Semester II", "registration", "Online pre-registration", date(2026, 12, 28), date(2027, 1, 1)),
    ("2026-27", "Semester II", "teaching", "Classes begin", date(2027, 1, 4), None),
    ("2026-27", "Semester II", "holiday", "Republic Day", date(2027, 1, 26), None),
    ("2026-27", "Semester II", "event", "Annual cultural festival", date(2027, 2, 12), date(2027, 2, 15)),
    ("2026-27", "Semester II", "exam", "Mid-semester examinations", date(2027, 2, 22), date(2027, 2, 27)),
    ("2026-27", "Semester II", "holiday", "Holi", date(2027, 3, 22), None),
    ("2026-27", "Semester II", "event", "Technical festival", date(2027, 3, 26), date(2027, 3, 28)),
    ("2026-27", "Semester II", "teaching", "Last day of classes", date(2027, 4, 30), None),
    ("2026-27", "Semester II", "exam", "End-semester examinations", date(2027, 5, 3), date(2027, 5, 11)),
    ("2026-27", "Summer", "break", "Summer vacation", date(2027, 5, 15), date(2027, 7, 18)),
    ("2026-27", "Summer", "teaching", "Summer term (backlog and fast-track courses)", date(2027, 5, 24), date(2027, 7, 9)),
    ("2027-28", "Semester I", "registration", "Registration (tentative)", date(2027, 7, 19), date(2027, 7, 22)),
    ("2027-28", "Semester I", "teaching", "Classes begin (tentative)", date(2027, 7, 26), None),
]

# Prerequisites for the courses the demo student meets first; everything else is derived in seed.py.
PREREQS = {
    "CHL501": ["CHL301", "CHL202"],   # Heat Transfer: Fluid Mechanics, Material and Energy Balances
    "CHL502": ["CHL302", "CHL102"],   # CRE: Thermodynamics, Physical and Organic Chemistry
    "CHL503": ["CHL303"],             # Process Data Analytics: Numerical Methods with Python
    "CHL601": ["CHL401"],
    "CHL602": ["CHL501"],
    "CHL603": ["CHL501", "CHL301"],
    "CHP701": ["CHL503", "CHL502"],
}

DESCRIPTIONS = {
    "CHL501": ("Steady and unsteady conduction, forced and natural convection, boiling and condensation, radiation exchange "
               "and the design of shell-and-tube and double-pipe heat exchangers using the LMTD and effectiveness-NTU methods."),
    "CHL502": ("Kinetics of homogeneous reactions, interpretation of batch reactor data, design of ideal batch, CSTR and plug-flow "
               "reactors, multiple reactions and selectivity, temperature effects, and an introduction to non-ideal flow."),
    "CHL503": ("Statistics for process engineers: regression on plant data, design of experiments, statistical process control "
               "with control charts, and Python workflows for cleaning and monitoring process data."),
}
