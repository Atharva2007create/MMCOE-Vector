import pytest
from context_nav import path_identity
from location_check import connected
from review_votes import adjudicate


@pytest.mark.parametrize(
    ("old", "new", "ok"),
    [
        ("/robotics/lab/", "/departments/robotics/lab/", True),
        ("/departments/ai-ml/lab/", "/departments/aiml/lab/", True),
        ("/pg-programme/mba/desk/", "/departments/computer/desk/", False),
        ("/departments/ai/lab", "/departments/ai/syllabus", False),
        ("/departments/ai/lab?q=2", "/departments/ai/lab", False),
    ],
)
def test_paths(old, new, ok):
    host = "https://mmcoe.edu.in"
    assert path_identity(host + old, host + new) == ok
    assert not path_identity(host + old, "https://other.example" + new)


def test_exact_link():
    o = {
        "version": "alias",
        "aliases": [
            {
                "destination": "target",
                "same_text": True,
                "same_title": True,
                "same_year": True,
            }
        ],
    }
    r = {
        "expected": ["alias"],
        "citations": [[["target"], "a"]],
        "audit": {"locations": [["target", "a", ["alias"]]]},
    }
    assert connected(r, o)
    for k in ("same_text", "same_title", "same_year"):
        o["aliases"][0][k] = False
        assert not connected(r, o)
        o["aliases"][0][k] = True
    r["citations"] = [[["target"], "b"]]
    assert not connected(r, o)
    assert adjudicate(None, None) == "pending"
