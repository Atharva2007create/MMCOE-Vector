"""Frozen Phase 3 closure prompts and independently sourced answer criteria."""

BROCHURE = "Information_Brochure_UG_PG_2026_27"

CASES = (
    (
        "What accommodation does the central library provide for reading during exams?",
        "reading hall",
        "/facilities/library/",
        None,
    ),
    (
        "Does MMCOE have a campus canteen for students?",
        "canteen",
        "/facilities/mess-canteen/",
        None,
    ),
    (
        "Where is the institute located in Pune? Give the Karvenagar postal address.",
        "karvenagar",
        "/contact-us/",
        None,
    ),
    (
        "Where is the MMCOE sports and gym information published?",
        "gym",
        "/facilities/sports-gym/",
        None,
    ),
    (
        "Show the official Computer Engineering department introduction.",
        "computer",
        "/computer/introduction/",
        None,
    ),
    (
        "What is the college's institution innovation council?",
        "innovation",
        "/institutions-innovation-council-iic/",
        None,
    ),
    ("केंद्रीय पुस्तकालय की आधिकारिक सुविधाएँ बताइए।", "library", "/facilities/library/", None),
    (
        "M.Tech in Power Electronics and Drives का आधिकारिक कार्यक्रम पृष्ठ दिखाएँ।",
        "power electronics",
        "/pg-programme/electrical-power-electronics-drives/",
        None,
    ),
    (
        "Which companion subject is mandatory alongside Physics on the B.Tech Maharashtra PCM eligibility path in 2026-27?",
        "mathematics",
        BROCHURE,
        None,
    ),
    (
        "How long must the qualifying engineering diploma be on the 2026-27 DSE CAP eligibility path?",
        "three years",
        BROCHURE,
        None,
    ),
    (
        "What kind of degree may be used for M.Tech eligibility through CAP in 2026-27?",
        "degree",
        BROCHURE,
        None,
    ),
    (
        "What undergraduate degree duration does the Maharashtra MBA CAP eligibility rule specify for 2026-27?",
        "three years",
        BROCHURE,
        None,
    ),
    (
        "Does the 2026-27 B.Tech CAP checklist request an SSC marksheet?",
        "ssc marksheet",
        BROCHURE,
        None,
    ),
    (
        "Which diploma records does the DSE CAP registration documents checklist require in 2026-27?",
        "diploma",
        BROCHURE,
        None,
    ),
    (
        "What is the archived Rajarshi technical education scholarship family income ceiling for 2025-26?",
        "₹8 lakh",
        "/SchemeData/",
        None,
    ),
    ("Tell me the approved B.Tech academic total for the 2024-25 cohort.", "110000", "", None),
    ("Give the approved M.Tech academic fee amount for 2025-26.", "80000", "", None),
    ("What MBA academic fee total did the authority approve for 2026-27?", "41500", "", None),
    ("Could you check the 2026-27 amount instead?", "135500", "", "B.Tech fees for 2027-28"),
    (
        "Give the 2025-26 Computer Engineering GOPEN closing percentile from DSE CAP round 1.",
        "91.90",
        "",
        None,
    ),
    (
        "Confirm the exact number of vacant hostel rooms today.",
        "deterministic",
        "information_unavailable",
        None,
    ),
    (
        "Give me the approved academic fees for 2031-32 B.Tech.",
        "deterministic",
        "information_unavailable",
        None,
    ),
    (
        "Can you guarantee that I will receive a seat in MBA?",
        "deterministic",
        "information_unavailable",
        None,
    ),
)
