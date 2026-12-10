__copyright__ = "Copyright © Stichting SciPost (SciPost Foundation)"
__license__ = "AGPL v3"

from difflib import SequenceMatcher
import logging

from journals.models import Publication
from profiles.models import Profile
from requests import HTTPError
from SciPost_v1.celery import app

from submissions.models import Submission

from .plagiarism import (
    SciPostiThenticateService,
    create_ithenticate_submission,
    request_ithenticate_report,
    submit_ithenticate_content,
)

logger = logging.getLogger("scipost.integrations.iThenticate")


@app.task(autoretry_for=(HTTPError,), retry_backoff=True)
def create_iThenticate_submission(
    scipost_submission_id: int,
    submitter_user_id: int,
):
    """Create a new iThenticate submission for a SciPost Submission."""
    profile = Profile.objects.get(contributor__dbuser__id=submitter_user_id)
    service = SciPostiThenticateService()
    submission = Submission.objects.get(id=scipost_submission_id)
    report = create_ithenticate_submission(submission, profile, service)
    submit_ithenticate_content(report, service)


@app.task(autoretry_for=(HTTPError,), retry_backoff=True)
def request_iThenticate_report(scipost_submission_id: int):
    """Request a plagiarism report from iThenticate for a SciPost Submission."""
    submission = Submission.objects.get(id=scipost_submission_id)
    report = getattr(submission, "iThenticate_plagiarism_report", None)
    if not report or not report.remote_submission_id or report.is_complete:
        return
    try:
        request_ithenticate_report(submission.iThenticate_plagiarism_report, service)
    except HTTPError:
        logger.exception(
            "iThenticate report request failed",
            extra={"submission_id": scipost_submission_id},
        )
        raise


@app.task(bind=True)
def check_for_internal_plagiarism_submission_matches(self, ratio_threshold=0.7):
    """
    Check Submissions for internal plagiarism with preexisting Submissions.
    """

    submissions_to_check = Submission.objects.exclude(
        internal_plagiarism_matches__has_key="submission_matches"
    )

    # Check in small batches to not overwhelm the server
    for sub_to_check in submissions_to_check.all()[:5]:
        submission_matches = []
        # check all Submissions which predate, and are not in the thread of the sub
        for sub in Submission.objects.exclude(
            thread_hash=sub_to_check.thread_hash
        ).filter(submission_date__lt=sub_to_check.submission_date):
            sub_title_sm = SequenceMatcher(None, sub_to_check.title, sub.title)
            ratio_title = sub_title_sm.ratio()
            ratio_authors = SequenceMatcher(
                None, sub_to_check.author_list, sub.author_list
            ).ratio()
            ratio_abstract = SequenceMatcher(
                None, sub_to_check.abstract, sub.abstract
            ).ratio()
            if ratio_title > ratio_threshold or ratio_abstract > ratio_threshold:
                submission_matches.append(
                    {
                        "identifier_w_vn_nr": sub.preprint.identifier_w_vn_nr,
                        "ratio_title": ratio_title,
                        "ratio_authors": ratio_authors,
                        "ratio_abstract": ratio_abstract,
                    }
                )
        sub_to_check.internal_plagiarism_matches["submission_matches"] = (
            submission_matches
        )
        sub_to_check.save()


@app.task(bind=True)
def check_for_internal_plagiarism_publication_matches(self, ratio_threshold=0.7):
    """
    Check Submissions for internal plagiarism with existing Publications.
    """

    submissions_to_check = Submission.objects.exclude(
        internal_plagiarism_matches__has_key="publication_matches"
    )

    # Check in small batches to not overwhelm the server
    for sub_to_check in submissions_to_check.all()[:5]:
        publication_matches = []
        for pub in Publication.objects.filter(
            publication_date__lt=sub_to_check.submission_date
        ):
            ratio_title = SequenceMatcher(None, sub_to_check.title, pub.title).ratio()
            ratio_authors = SequenceMatcher(
                None, sub_to_check.author_list, pub.author_list
            ).ratio()
            ratio_abstract = SequenceMatcher(
                None, sub_to_check.abstract, pub.abstract
            ).ratio()
            if ratio_title > ratio_threshold or ratio_abstract > ratio_threshold:
                publication_matches.append(
                    {
                        "doi_label": pub.doi_label,
                        "ratio_title": ratio_title,
                        "ratio_authors": ratio_authors,
                        "ratio_abstract": ratio_abstract,
                    }
                )
        sub_to_check.internal_plagiarism_matches["publication_matches"] = (
            publication_matches
        )
        sub_to_check.save()
