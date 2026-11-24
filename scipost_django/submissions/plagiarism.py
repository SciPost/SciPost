__copyright__ = "Copyright © Stichting SciPost (SciPost Foundation)"
__license__ = "AGPL v3"


from django.conf import settings
from django.urls import reverse

import ithenticate_python_api.core as TCA

from journals.models.journal import Journal
from profiles.models import Profile

from typing import TYPE_CHECKING

from scipost.utils import build_absolute_uri_using_site

if TYPE_CHECKING:
    from submissions.models.submission import Submission


class SciPostiThenticateService(TCA.iThenticateService):
    def __init__(self):
        super().__init__(
            tenant=settings.TCA_TENANT,
            api_key=settings.TCA_API_KEY,
            integration_name=settings.TCA_INTEGRATION_NAME,
            integration_version=settings.TCA_INTEGRATION_VERSION,
        )

        # Attempt to register a webhook if it doesn't exist yet
        self.register_webhook()

    def register_webhook(self):
        """Register the webhook for the SciPost iThenticate integration if it doesn't exist yet."""
        webhook_url = build_absolute_uri_using_site(
            reverse("submissions:ithenticate-webhook")
        )
        existing_webhooks = self.client.get_webhooks()
        webhook_exists = any(
            webhook.url == webhook_url for webhook in existing_webhooks
        )

        if not webhook_exists:
            webhook = TCA.Webhook.from_url(
                webhook_url, signing_secret=settings.TCA_WEBHOOK_SIGNING_SECRET
            )
            webhook.set_client(self.client)
            webhook.create()

    @classmethod
    def tca_user_from_profile(cls, profile: Profile) -> TCA.User:
        """Create an iThenticate user from a SciPost Profile."""
        return TCA.User(
            id=str(profile.id),
            given_name=profile.first_name,
            family_name=profile.last_name,
            email=profile.email or "unknown@example.com",
        )

    def tca_group_for_submission(self, submission: "Submission") -> TCA.Group:
        """
        Create an iThenticate group/context for the TCA Submission of the form:
        <Context> - <Group> == <Journal Name> - <YYYY-MM>
        """
        journal_context = TCA.GroupContext(
            name=submission.submitted_to.doi_label,
            owners=[
                self.tca_user_from_profile(profile)
                for profile in Profile.objects.filter(
                    contributor__dbuser__groups__name="Editorial Administration"
                )
            ],
        )

        year_month = submission.submission_date.strftime("%Y-%m")
        group = TCA.Group(
            id=f"{submission.submitted_to.doi_label}-{year_month}",
            name=year_month,
            type=TCA.GroupType.FOLDER,
            context=journal_context,
        )
        group.set_client(self.client)

        return group

    def tca_submission_from_submission(
        self, submission: "Submission"
    ) -> TCA.Submission:
        """Create an iThenticate submission from a SciPost Submission."""
        group = self.tca_group_for_submission(submission)

        tca_sub = TCA.Submission(
            title=submission.title,
            authors=[
                self.tca_user_from_profile(profile)
                for author in submission.author_profiles.all()
                if (profile := author.profile)
            ],
            group=group,
            group_context=group.context,
            custom_metadata={
                "preprint_identifier": submission.preprint.identifier_w_vn_nr
            },
            submitter_default_permission_set=TCA.UserRole.EDITOR,
            owner_default_permission_set=TCA.UserRole.APPLICANT,
        )
        tca_sub.set_client(self.client)

        return tca_sub