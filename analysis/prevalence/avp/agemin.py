from bs4 import BeautifulSoup
from . import Detector


class AgeMin(Detector):
    @staticmethod
    def run_checks(webpage: str, soup: BeautifulSoup) -> dict[str, bool]:
        # https://agemin.com — AI-Powered Identity Verification
        # Wildcard check: the domain anywhere in the page (script, iframe, link,
        # inline JS, CSP or plain text).

        return {
            "domain": "agemin.com" in webpage,
        }


def test_agemin_domain():
    fixture = '<script src="https://cdn.agemin.com/widget.js"></script>'
    soup = BeautifulSoup(fixture, "lxml")
    assert Detector.detect(AgeMin.run_checks(fixture, soup))
