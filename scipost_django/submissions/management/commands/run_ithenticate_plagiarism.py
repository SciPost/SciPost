__copyright__ = "Copyright © Stichting SciPost (SciPost Foundation)"
__license__ = "AGPL v3"


from django.core.management.base import BaseCommand

from submissions.constants import STATUS_SENT
from submissions.models.submission import Submission
from submissions.tasks import request_iThenticate_report


class Command(BaseCommand):
    help = (
        "Queues iThenticate report generation for manuscripts already uploaded to v2."
    )
    BASE_COUNTDOWN = 6  # seconds
    MAX_TO_PROCESS = 1  # maximum number of submissions to process in one run

    def handle(self, *args, **options):
        submissions = (
            Submission.objects.filter(
                status__in=Submission.STAGE_INCOMING + Submission.STAGE_PREASSIGNMENT
            )
            .order_by("submission_date")
            .select_related("iThenticate_plagiarism_report")
        )

        not_generated = submissions.filter(
            iThenticate_plagiarism_report__status=STATUS_SENT,
            iThenticate_plagiarism_report__submission_raw_data__has_key="id",
        )
        for i, submission in enumerate(not_generated[: self.MAX_TO_PROCESS]):
            request_iThenticate_report.apply_async(
                (submission.id,),
                countdown=self.BASE_COUNTDOWN * i + self.BASE_COUNTDOWN // 2,
            )
            self.stdout.write(
                self.style.SUCCESS(
                    f"Requesting iThenticate report for SciPost Submission {submission.id}"
                )
            )
