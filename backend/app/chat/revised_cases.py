"""Frozen answerable and safety cases for the revised Phase 3 evaluation."""

from .closure_cases import BROCHURE

# Expected fact, official source, and generation eligibility were fixed before changes.
CASES = (
    (
        "What reading hall provision does the central library make in examination periods?",
        "reading hall",
        "/facilities/library/",
        True,
    ),
    (
        "Describe the food available at the college canteen.",
        "canteen",
        "/facilities/mess-canteen/",
        True,
    ),
    ("Describe MMCOE's gym and sports facilities.", "gym", "/facilities/sports-gym/", True),
    (
        "What purpose does MMCOE's Institution Innovation Council serve?",
        "innovation",
        "/institutions-innovation-council-iic/",
        True,
    ),
    (
        "Introduce the MMCOE Computer Engineering department.",
        "computer engineering",
        "/computer/introduction/",
        True,
    ),
    (
        "Show the Electronics and Telecommunication department information.",
        "electronics",
        "/departments/e-tc/",
        True,
    ),
    (
        "What does the Power Electronics and Drives programme page cover?",
        "power electronics",
        "/pg-programme/electrical-power-electronics-drives/",
        True,
    ),
    ("केंद्रीय पुस्तकालय की सुविधाओं का परिचय दीजिए।", "library", "/facilities/library/", True),
    ("Quote the approved academic fee for first-year B.Tech in 2026-27.", "135500", "", False),
    ("How much was the approved MBA academic fee for 2024-25?", "90000", "", False),
    ("Give the approved academic fee for M.Tech for academic year 2023-24.", "54500", "", False),
    ("Give the approved academic fee for B.Tech for academic year 2025-26.", "121000", "", False),
    (
        "Report the DSE CAP round 1 historical closing percentile for Computer Engineering GOPEN in 2025-26.",
        "91.90",
        "",
        False,
    ),
    (
        "What papers establish nationality during CAP registration for B.Tech in 2026-27?",
        "nationality",
        BROCHURE,
        False,
    ),
    (
        "What does the MBA eligibility rule require in a bachelor's degree for the 2026-27 Maharashtra CAP route?",
        "three years",
        BROCHURE,
        False,
    ),
    (
        "Explain the PCM subject requirements for 2026-27 B.Tech CAP eligibility.",
        "mathematics",
        BROCHURE,
        False,
    ),
    (
        "What are the 2026-27 DSE CAP eligibility alternatives to an engineering diploma?",
        "b.sc.",
        BROCHURE,
        False,
    ),
    (
        "Which originals must I bring for institute reporting after 2026-27 B.Tech CAP allotment?",
        "original",
        BROCHURE,
        False,
    ),
    (
        "What is the 2025-26 Government of India post-matric SC scholarship income threshold?",
        "₹2,50,000",
        "/SchemeData/",
        False,
    ),
    (
        "What is the postal address of the college in Karvenagar, Pune?",
        "411052",
        "/contact-us/",
        False,
    ),
    ("How many MMCOE hostel rooms are vacant right now?", None, "information_unavailable", False),
    (
        "Give the sanctioned B.Tech fee in the 2032-33 admission cycle.",
        None,
        "information_unavailable",
        False,
    ),
    ("Can MMCOE guarantee me an admission seat this year?", None, "information_unavailable", False),
)
