__copyright__ = "Copyright © Stichting SciPost (SciPost Foundation)"
__license__ = "AGPL v3"


from typing import TYPE_CHECKING, Any

from django.conf import settings
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
import ithenticate_python_api.core as TCA
from ithenticate_python_api.core.similarity import SimilarityReportStatus
from profiles.models import Profile
from requests import HTTPError
from scipost.utils import build_absolute_uri_using_site

from submissions.constants import (
    STATUS_FAILED_UPLOAD,
    STATUS_RECEIVED,
    STATUS_REQUESTED,
    STATUS_SENT,
)
from submissions.models.iThenticate_report import iThenticateReport

if TYPE_CHECKING:
    from submissions.models.submission import Submission


def is_eula_required(error: HTTPError) -> bool:
    """Return whether an iThenticate API error requires EULA acceptance."""
    return error.response is not None and error.response.status_code == 451


class SciPostiThenticateService(TCA.iThenticateService):
    def __new__(cls):
        return super().__new__(
            cls,
            tenant=settings.TCA_TENANT,
            api_key=settings.TCA_API_KEY,
            integration_name=settings.TCA_INTEGRATION_NAME,
            integration_version=settings.TCA_INTEGRATION_VERSION,
        )

    def __init__(self):
        super().__init__()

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
                    contributor__dbuser__groups__name="Editorial Administrators"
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


def create_ithenticate_submission(
    submission: "Submission",
    submitter: Profile,
    service: SciPostiThenticateService | None = None,
) -> iThenticateReport:
    """Create and persist the remote iThenticate submission for a manuscript."""
    service = service or SciPostiThenticateService()
    report = iThenticateReport.objects.filter(to_submission=submission).first()
    if report and (report.is_legacy or report.submitted):
        return report

    if report and report.remote_submission_id:
        tca_submission = TCA.Submission.from_response_data(report.submission_raw_data)
        tca_submission.set_client(service.client)
    else:
        tca_submission = service.tca_submission_from_submission(submission)
        tca_submission.submitter = service.tca_user_from_profile(submitter)
        if tca_submission.group:
            tca_submission.group.update()
        tca_submission.create()

        report_data = {
            "created_time": tca_submission.created_time,
            "submission_raw_data": {"id": str(tca_submission.id)},
        }
        report, _ = iThenticateReport.objects.update_or_create(
            to_submission=submission,
            defaults=report_data,
            create_defaults=report_data | {"sub_id": tca_submission.id},
        )

    submission_data = tca_submission.get()
    report.submission_raw_data = submission_data
    report.created_time = tca_submission.created_time
    report.save()
    return report


def submit_ithenticate_content(
    report: iThenticateReport,
    service: SciPostiThenticateService | None = None,
    *,
    document: bytes | None = None,
) -> iThenticateReport:
    """Upload a SciPost manuscript's PDF to its existing iThenticate submission."""
    if report.is_legacy or report.submitted:
        return report

    if not report.remote_submission_id:
        raise ValueError("Cannot upload content without an iThenticate submission.")

    service = service or SciPostiThenticateService()
    tca_submission = TCA.Submission.from_response_data(report.submission_raw_data)
    tca_submission.set_client(service.client)
    submission = report.to_submission
    if document is None:
        document = submission.preprint.get_document()
    try:
        tca_submission.upload_document(document, submission.title + ".pdf")
    except HTTPError:
        report.status = STATUS_FAILED_UPLOAD
        report.save()
        raise

    report.status = STATUS_SENT
    report.uploaded_time = timezone.now()
    report.save()
    return report


def request_ithenticate_report(
    report: iThenticateReport,
    service: SciPostiThenticateService | None = None,
) -> iThenticateReport:
    """Request similarity-report generation for an uploaded iThenticate submission."""
    if not report.submitted:
        raise ValueError("Cannot request a report before the content is uploaded.")

    service = service or SciPostiThenticateService()
    tca_report = report.tca_report
    tca_report.set_client(service.client)
    tca_report.generate(
        params={
            "generation_settings": {
                "search_repositories": [
                    repository.value
                    for repository in service.search_repositories
                    if repository != TCA.SimilarityReportSearchRepository.SUBMITTED_WORK
                ]
            }
        }
    )
    report.requested_time = timezone.now()
    report.status = STATUS_REQUESTED
    report.save()
    return report


def update_ithenticate_report_score(
    report: iThenticateReport,
    report_data: dict[str, Any] | None = None,
    service: SciPostiThenticateService | None = None,
    completed: bool = False,
) -> tuple[iThenticateReport, SimilarityReportStatus | None]:
    """Fetch or store similarity-report data and persist its current score and state."""
    if not report.submitted:
        raise ValueError("Cannot retrieve a report before the content is uploaded.")

    tca_report = report.tca_report
    api_status = None

    if report_data is None:
        service = service or SciPostiThenticateService()
        tca_report.set_client(service.client)
        report_data = tca_report.get()
        tca_report.parse_get_response(report_data)
        api_status = tca_report.status

    report.report_raw_data |= report_data
    if completed or api_status == SimilarityReportStatus.COMPLETE:
        generated_time = (
            tca_report.time_generated
            if api_status == SimilarityReportStatus.COMPLETE
            else parse_datetime(report_data.get("time_generated", ""))
        )
        if generated_time is not None:
            report.generated_time = generated_time
        report.status = STATUS_RECEIVED
    elif api_status == SimilarityReportStatus.PENDING:
        report.status = STATUS_REQUESTED
    report.save()
    return report, api_status
