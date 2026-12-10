__copyright__ = "Copyright © Stichting SciPost (SciPost Foundation)"
__license__ = "AGPL v3"


import logging

from colleges.permissions import is_edadmin
from django import forms
from django.contrib import messages
from django.http import Http404, HttpResponseBadRequest
from django.shortcuts import redirect
from django.views import View
from django.views.generic.detail import DetailView, SingleObjectMixin
from ithenticate_python_api.core.similarity import SimilarityReportStatus
from requests import HTTPError, RequestException

from submissions.constants import STATUS_PROCESSED, STATUS_SENT
from submissions.exceptions import PreprintDocumentNotFoundError
from submissions.models import Submission
from submissions.plagiarism import (
    SciPostiThenticateService,
    create_ithenticate_submission,
    request_ithenticate_report,
    submit_ithenticate_content,
    update_ithenticate_report_score,
)

logger = logging.getLogger("scipost.integrations.iThenticate")


class iThenticatePDFForm(forms.Form):
    file = forms.FileField(label="Manuscript PDF")

    def clean_file(self):
        document = self.cleaned_data["file"]
        if document.read(5) != b"%PDF-":
            raise forms.ValidationError("Select a PDF file.")
        document.seek(0)
        return document


def _handle_api_error(request, message):
    logger.warning(message, exc_info=True)
    messages.error(request, message)


def submit_for_plagiarism(request, submission):
    report = getattr(submission, "iThenticate_plagiarism_report", None)
    if report and report.is_legacy:
        messages.warning(request, "This historical iThenticate report is read-only.")
        return None
    if report and (report.submitted or report.is_complete):
        messages.warning(
            request, "This submission has already been sent to iThenticate."
        )
        return None

    contributor = getattr(request.user, "contributor", None)
    profile = getattr(contributor, "profile", None)
    if profile is None:
        messages.error(
            request, "A contributor profile is required to submit a manuscript."
        )
        return None

    if "file" in request.FILES or "manual_pdf" in request.POST:
        form = iThenticatePDFForm(request.POST, request.FILES)
        if not form.is_valid():
            return form
        document = form.cleaned_data["file"].read()
    else:
        try:
            document = submission.preprint.get_document()
        except (PreprintDocumentNotFoundError, RequestException):
            messages.warning(
                request, "The preprint PDF could not be retrieved. Upload it manually."
            )
            return iThenticatePDFForm()

    try:
        service = SciPostiThenticateService()
        report = create_ithenticate_submission(submission, profile, service)
        submit_ithenticate_content(report, service, document=document)
    except HTTPError:
        return _handle_api_error(
            request, "Could not submit the manuscript to iThenticate."
        )

    messages.success(request, "The manuscript was uploaded to iThenticate.")


def poll_plagiarism_report(request, submission):
    report = getattr(submission, "iThenticate_plagiarism_report", None)
    if not report or not report.remote_submission_id or not report.submitted:
        messages.warning(
            request, "A v2 upload is required before checking report status."
        )
        return None
    if report.is_complete:
        messages.info(request, "The iThenticate report is ready.")
        return None

    try:
        service = SciPostiThenticateService()
    except HTTPError as error:
        return _handle_api_error(request, "Could not connect to iThenticate.")

    try:
        report, api_status = update_ithenticate_report_score(report, service=service)
    except HTTPError as error:
        if error.response is None or error.response.status_code != 404:
            return _handle_api_error(
                request, "Could not retrieve the iThenticate report."
            )
        if report.status not in (STATUS_SENT, STATUS_PROCESSED):
            messages.warning(request, "The iThenticate report is not available yet.")
            return None
    else:
        if api_status == SimilarityReportStatus.COMPLETE:
            messages.success(request, "The iThenticate report is ready.")
            return None
        if api_status != SimilarityReportStatus.ERROR:
            messages.info(request, "The iThenticate report is not available yet.")
            return None

    try:
        request_ithenticate_report(report, service)
    except HTTPError as error:
        return _handle_api_error(request, "Could not request the iThenticate report.")
    messages.success(request, "iThenticate report generation has been requested.")


def open_plagiarism_report(request, submission):
    report = getattr(submission, "iThenticate_plagiarism_report", None)
    if not report or not report.is_viewable:
        raise Http404("No viewable iThenticate report for this submission.")

    try:
        url = report.get_report_url(getattr(request.user, "contributor", None))
    except HTTPError as error:
        response = _handle_api_error(request, "Could not open the iThenticate report.")
        if response is not None:
            return response
    except ValueError as error:
        messages.error(request, str(error))
    else:
        if not url:
            raise Http404("No viewer URL returned for this iThenticate report.")
        return redirect(url)

    return redirect(report.get_absolute_url())


class PlagiarismView(DetailView):
    permission_required = "scipost.can_do_plagiarism_checks"
    queryset = Submission.objects.all()
    slug_field = "preprint__identifier_w_vn_nr"
    slug_url_kwarg = "identifier_w_vn_nr"
    template_name = "submissions/admin/iThenticate_plagiarism_report.html"

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        action = request.POST.get("action")
        if action == "submit":
            result = submit_for_plagiarism(request, self.object)
            if isinstance(result, iThenticatePDFForm):
                self.object.refresh_from_db()
                return self.render_to_response(self.get_context_data(pdf_form=result))
        elif action == "poll":
            result = poll_plagiarism_report(request, self.object)
        else:
            return HttpResponseBadRequest("Unknown plagiarism-check action.")

        if result is not None:
            return result
        return redirect(request.path)


class PlagiarismReportViewer(SingleObjectMixin, View):
    permission_required = "scipost.can_do_plagiarism_checks"
    queryset = Submission.objects.all()
    slug_field = "preprint__identifier_w_vn_nr"
    slug_url_kwarg = "identifier_w_vn_nr"

    def get_queryset(self):
        if is_edadmin(self.request.user):
            return Submission.objects.all()
        return super().get_queryset()

    def get(self, request, *args, **kwargs):
        return open_plagiarism_report(request, self.get_object())
