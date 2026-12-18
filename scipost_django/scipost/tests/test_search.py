__copyright__ = "Copyright © Stichting SciPost (SciPost Foundation)"
__license__ = "AGPL v3"

from django.test import TestCase
from django.urls import reverse
from journals.factories import JournalPublicationFactory
from submissions.factories import SubmissionFactory

from scipost.search import SearchFilter


class SiteSearchTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.publication = JournalPublicationFactory(
            in_journal__active=True,
            title="Quantum A+B & C",
            abstract="Magnetic chains",
        )
        cls.submission = SubmissionFactory(title="Quantum A+B & C")
        SubmissionFactory(title="Quantum A+B & C", visible_public=False)

    def test_query_link_and_public_results(self):
        response = self.client.get(reverse("scipost:search"), {"q": "A+B & C"})
        self.assertContains(response, 'value="A+B &amp; C"', count=2)
        self.assertContains(response, self.publication.get_absolute_url())
        self.assertNotContains(response, "Subsidies (FinAdmin)")

        response = self.client.get(
            reverse("scipost:search_fragment", args=["submission"]),
            {"part": "results", "q": "A+B & C"},
        )
        self.assertContains(response, "1 result")
        self.assertContains(response, self.submission.get_absolute_url())
        self.assertNotContains(response, "<form")

    def test_advanced_filters_are_combined_and_can_be_disabled(self):
        url = reverse("scipost:search_fragment", args=["publication"])
        title = SearchFilter("title", "icontains", "Quantum")
        abstract = SearchFilter("abstract", "icontains", "Unrelated")
        params = {"mode": "advanced", "filter": [title.encoded, abstract.encoded]}

        response = self.client.get(url, params)
        self.assertContains(response, "0 results")

        response = self.client.get(url, {**params, "action": f"toggle:{abstract.key}"})
        self.assertContains(response, "1 result")
        self.assertContains(response, "Enable")

    def test_invalid_regular_expression_stays_in_the_draft(self):
        response = self.client.get(
            reverse("scipost:search_fragment", args=["publication"]),
            {
                "mode": "advanced",
                "action": "add",
                "field": "title",
                "lookup": "regex",
                "value": "[",
            },
        )
        self.assertContains(response, "Enter a valid regular expression.")
        self.assertNotContains(response, 'name="filter"')
