from bs4 import BeautifulSoup
from . import Detector


class AgeKey(Detector):
    @staticmethod
    def run_checks(webpage: str, soup: BeautifulSoup) -> dict[str, bool]:
        # https://agekey.org — Privacy-First Age Verification
        # Wildcard check: the domain anywhere in the page (script, iframe, link,
        # inline JS, CSP or plain text).

        return {
            "domain": "agekey.org" in webpage,
        }


def test_agekey_domain():
    fixture = '<a href="https://verify.agekey.org/start">Verify Age</a>'
    soup = BeautifulSoup(fixture, "lxml")
    assert Detector.detect(AgeKey.run_checks(fixture, soup))
