__copyright__ = "Copyright © Stichting SciPost (SciPost Foundation)"
__license__ = "AGPL v3"

from common.helpers.test import add_groups_and_permissions
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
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

    def test_finadmin_search_requires_subsidy_permission(self):
        url = reverse("scipost:search_subsidies")
        self.assertEqual(self.client.get(url).status_code, 403)

        add_groups_and_permissions()
        user = get_user_model().objects.create_user(username="subsidy-search")
        user.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="scipost", codename="can_manage_subsidies"
            )
        )
        self.client.force_login(user)

        response = self.client.get(reverse("scipost:search"))
        self.assertContains(response, "Subsidies (FinAdmin)")
        response = self.client.get(url, {"q": "Example University"})
        self.assertContains(response, reverse("finances:_hx_subsidy_list"))
        self.assertContains(response, 'value="Example University"')
        self.assertContains(response, "<form", count=1)
