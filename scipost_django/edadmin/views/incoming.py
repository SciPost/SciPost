__copyright__ = "Copyright © Stichting SciPost (SciPost Foundation)"
__license__ = "AGPL v3"


from colleges.permissions import is_edadmin
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.contenttypes.models import ContentType
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from guardian.shortcuts import get_objects_for_user
from ithenticate_python_api.core.similarity import SimilarityReportStatus
from journals.models import Publication
from mails.utils import DirectMailUtil
from pins.models import Note
from requests import HTTPError
from scipost.permissions import HTMXResponse
from submissions.constants import STATUS_PROCESSED, STATUS_SENT
from submissions.models import (
    InternalPlagiarismAssessment,
    Submission,
    iThenticatePlagiarismAssessment,
    iThenticateReport,
)
from submissions.plagiarism import (
    SciPostiThenticateService,
    create_ithenticate_submission,
    is_eula_required,
    request_ithenticate_report,
    submit_ithenticate_content,
    update_ithenticate_report_score,
)

from edadmin.forms import (
    InternalPlagiarismAssessmentForm,
    SubmissionAdmissibilityForm,
    SubmissionAdmissionForm,
    iThenticatePlagiarismAssessmentForm,
)

#################
# Admissibility #
#################


@login_required
@user_passes_test(is_edadmin)
def _hx_submission_admissibility(request, identifier_w_vn_nr):
    submission = get_object_or_404(
        Submission, preprint__identifier_w_vn_nr=identifier_w_vn_nr
    )

    if submission.on_hold:
        return HTMXResponse(
            "This submission is on hold and cannot be assessed for admissibility. Please take it off hold first.",
            tag="danger",
        )

    form = SubmissionAdmissibilityForm(request.POST or None, submission=submission)
    if form.is_valid():
        if form.cleaned_data["admissibility"] == "pass":
            Submission.objects.filter(pk=submission.id).update(
                status=Submission.ADMISSIBLE
            )
            submission.add_event_for_edadmin("Submission admissibility passed")
        else:  # inadmissible, inform authors and set status to ADMISSION_FAILED
            Submission.objects.filter(pk=submission.id).update(
                status=Submission.ADMISSION_FAILED
            )
            submission.add_event_for_edadmin("Submission admissibility failed")
            # send authors admission failed email
            mail_util = DirectMailUtil(
                "authors/admission_failed",
                submission=submission,
                rejection_email_text=form.cleaned_data["rejection_email_text"],
            )
            mail_util.send_mail()

            Note.objects.create(
                visibility=Note.VISIBILITY_INTERNAL,
                author=request.user.contributor,
                regarding_content_type=ContentType.objects.get_for_model(Submission),
                regarding_object_id=submission.id,
                title="Admissibility failed email sent",
                description="Email customized with:\n\n"
                + form.cleaned_data["rejection_email_text"],
            )
        submission.refresh_from_db()
        # trigger re-rendering of the details-contents div
        response = HttpResponse()
        response["HX-Trigger"] = f"submission-{submission.pk}-tab-edadmin-updated"
        return response
    context = {
        "submission": submission,
        "form": form,
    }
    return render(
        request,
        "edadmin/incoming/_hx_submission_admissibility_form.html",
        context,
    )


########################
# Plagiarism: internal #
########################


@login_required
@user_passes_test(is_edadmin)
def _hx_plagiarism_internal(request, identifier_w_vn_nr):
    submission = get_object_or_404(
        Submission, preprint__identifier_w_vn_nr=identifier_w_vn_nr
    )

    submission_matches = [
        {
            "submission": s,
            "ratio_title": m["ratio_title"],
            "ratio_authors": m["ratio_authors"],
            "ratio_abstract": m["ratio_abstract"],
        }
        for m in submission.internal_plagiarism_matches.get("submission_matches", [])
        if (
            s := Submission.objects.filter(
                preprint__identifier_w_vn_nr=m["identifier_w_vn_nr"]
            ).first()
        )
    ]

    publication_matches = [
        {
            "publication": p,
            "ratio_title": m["ratio_title"],
            "ratio_authors": m["ratio_authors"],
            "ratio_abstract": m["ratio_abstract"],
        }
        for m in submission.internal_plagiarism_matches.get("publication_matches", [])
        if (p := Publication.objects.filter(doi_label=m["doi_label"]).first())
    ]

    context = {
        "submission": submission,
        "submission_matches": submission_matches,
        "publication_matches": publication_matches,
    }

    return render(request, "edadmin/incoming/_hx_plagiarism_internal.html", context)


@login_required
@user_passes_test(is_edadmin)
def _hx_plagiarism_internal_assess(request, identifier_w_vn_nr):
    submission = get_object_or_404(
        Submission, preprint__identifier_w_vn_nr=identifier_w_vn_nr
    )
    # if Submission has no assessment yet, create one:
    try:
        submission.internal_plagiarism_assessment
    except InternalPlagiarismAssessment.DoesNotExist:
        assessment = InternalPlagiarismAssessment(submission=submission)
        assessment.save()
        submission.refresh_from_db()
    form = InternalPlagiarismAssessmentForm(
        request.POST or None,
        instance=submission.internal_plagiarism_assessment,
    )
    if form.is_valid():  # trigger re-rendering of details-contents div
        assessment = form.save()
        response = HttpResponse()
        response["HX-Trigger"] = f"submission-{submission.pk}-tab-edadmin-updated"
        return response
    context = {
        "submission": submission,
        "form": form,
    }
    return render(
        request,
        "edadmin/incoming/_hx_plagiarism_internal_assess.html",
        context,
    )


###########################
# Plagiarism: iThenticate #
###########################


@login_required
@user_passes_test(is_edadmin)
def _hx_plagiarism_iThenticate(request, identifier_w_vn_nr):
    submission = get_object_or_404(
        Submission, preprint__identifier_w_vn_nr=identifier_w_vn_nr
    )
    context = {"submission": submission}
    return render(request, "edadmin/incoming/_hx_plagiarism_iThenticate.html", context)


@login_required
@user_passes_test(is_edadmin)
def _hx_plagiarism_iThenticate_assess(request, identifier_w_vn_nr):
    submission = get_object_or_404(
        Submission, preprint__identifier_w_vn_nr=identifier_w_vn_nr
    )
    # if Submission has no assessment yet, create one:
    try:
        submission.iThenticate_plagiarism_assessment
    except iThenticatePlagiarismAssessment.DoesNotExist:
        assessment = iThenticatePlagiarismAssessment(submission=submission)
        assessment.save()
        submission.refresh_from_db()
    form = iThenticatePlagiarismAssessmentForm(
        request.POST or None,
        instance=submission.iThenticate_plagiarism_assessment,
    )
    if form.is_valid():  # trigger re-rendering of details-contents div
        assessment = form.save()
        response = HttpResponse()
        response["HX-Trigger"] = f"submission-{submission.pk}-tab-edadmin-updated"
        return response
    context = {
        "submission": submission,
        "form": form,
    }
    return render(
        request,
        "edadmin/incoming/_hx_plagiarism_iThenticate_assess.html",
        context,
    )


@login_required
@user_passes_test(is_edadmin)
def _hx_plagiarism_iThenticate_report_submit(request, identifier_w_vn_nr):
    submission = get_object_or_404(
        Submission, preprint__identifier_w_vn_nr=identifier_w_vn_nr
    )

    try:
        service = SciPostiThenticateService()
        report = create_ithenticate_submission(
            submission, request.user.contributor.profile, service
        )
        submit_ithenticate_content(report, service)
    except HTTPError as error:
        messages.error(
            request,
            f"Error creating iThenticate submission: {error}",
        )
        return render(
            request,
            "edadmin/incoming/_hx_plagiarism_iThenticate.html",
            {"submission": submission},
        )

    submission.refresh_from_db()
    report.refresh_from_db()
    messages.success(request, "iThenticate submission created successfully.")
    return render(
        request,
        "edadmin/incoming/_hx_plagiarism_iThenticate.html",
        {"submission": submission},
    )


@login_required
@user_passes_test(is_edadmin)
def _hx_plagiarism_iThenticate_report_poll(request, identifier_w_vn_nr):
    submission = get_object_or_404(
        Submission, preprint__identifier_w_vn_nr=identifier_w_vn_nr
    )
    try:
        report = submission.iThenticate_plagiarism_report
    except iThenticateReport.DoesNotExist:
        report = None

    if not report or not report.submitted:
        messages.warning(
            request,
            "You must submit the iThenticate document before checking its status.",
        )
        return render(
            request,
            "edadmin/incoming/_hx_plagiarism_iThenticate.html",
            {"submission": submission},
        )

    service = SciPostiThenticateService()
    try:
        report, api_status = update_ithenticate_report_score(report, service=service)
    except HTTPError as error:
        if is_eula_required(error):
            return _redirect_to_ithenticate_eula(request)
        if error.response is not None and error.response.status_code == 404:
            if report.status in (STATUS_SENT, STATUS_PROCESSED):
                try:
                    request_ithenticate_report(report, service)
                except HTTPError as request_error:
                    if is_eula_required(request_error):
                        return _redirect_to_ithenticate_eula(request)

                    messages.error(
                        request,
                        f"Error requesting the iThenticate report: {request_error}",
                    )
                    return render(
                        request,
                        "edadmin/incoming/_hx_plagiarism_iThenticate.html",
                        {"submission": submission},
                    )
                report.refresh_from_db()
                messages.success(
                    request,
                    "The document is uploaded. Report generation has been requested.",
                )
            else:
                messages.warning(
                    request,
                    "The iThenticate report is not available yet.",
                )
        else:
            messages.error(
                request,
                f"Error retrieving the iThenticate report: {error}",
            )
    else:
        if api_status == SimilarityReportStatus.COMPLETE:
            messages.success(request, "iThenticate report retrieved successfully.")
        elif api_status == SimilarityReportStatus.PENDING:
            messages.warning(
                request,
                "The iThenticate report is still being generated. Check again later.",
            )
        elif api_status == SimilarityReportStatus.ERROR:
            try:
                request_ithenticate_report(report, service)
            except HTTPError as request_error:
                if is_eula_required(request_error):
                    return _redirect_to_ithenticate_eula(request)
                messages.error(
                    request,
                    f"The previous report generation failed, and retrying failed: {request_error}",
                )
            else:
                messages.warning(
                    request,
                    "The previous report generation failed. A new request was submitted.",
                )
        else:
            messages.warning(
                request,
                "The iThenticate report is not available yet. Check again later.",
            )

    return render(
        request,
        "edadmin/incoming/_hx_plagiarism_iThenticate.html",
        {"submission": submission},
    )


@login_required
@user_passes_test(is_edadmin)
def iThenticate_report_viewer(request, identifier_w_vn_nr):
    submission = get_object_or_404(
        Submission, preprint__identifier_w_vn_nr=identifier_w_vn_nr
    )

    try:
        report = submission.iThenticate_plagiarism_report
    except submission.iThenticate_plagiarism_report.RelatedObjectDoesNotExist:
        raise Http404("No iThenticate report found for this submission.")

    try:
        contributor = request.user.contributor
        report_url = report.get_report_url(contributor)
    except ValueError as e:
        return HTMXResponse(
            f"Error generating iThenticate report URL: {str(e)}", tag="danger"
        )

    return redirect(report_url)


#############
# Admission #
#############


@login_required
@user_passes_test(is_edadmin)
def _hx_submission_admission(request, identifier_w_vn_nr):
    submission = get_object_or_404(
        Submission, preprint__identifier_w_vn_nr=identifier_w_vn_nr
    )

    if submission.on_hold:
        return HTMXResponse(
            "This submission is on hold and cannot be admitted. Please take it off hold first.",
            tag="danger",
        )

    form = SubmissionAdmissionForm(request.POST or None)
    if form.is_valid():
        if form.cleaned_data["choice"] == "pass":
            Submission.objects.filter(pk=submission.id).update(
                status=Submission.PREASSIGNMENT,
                checks_cleared_date=timezone.now(),
            )
            submission.add_event_for_edadmin("Submission admission passed")
            # send authors admission passed email
            # mail_util = DirectMailUtil(
            #     "authors/admission_passed",
            #     submission=submission,
            #     comments_for_authors=form.cleaned_data["comments_for_authors"],
            # )
        else:  # inadmissible, inform authors and set status to ADMISSION_FAILED
            Submission.objects.filter(pk=submission.id).update(
                status=Submission.ADMISSION_FAILED,
                completion_date=timezone.now().date(),
            )
            submission.add_event_for_edadmin("Submission admission failed")
            # send authors admission failed email
            mail_util = DirectMailUtil(
                "authors/admission_failed",
                submission=submission,
                rejection_email_text=form.cleaned_data["rejection_email_text"],
            )
            mail_util.send_mail()

            Note.objects.create(
                visibility=Note.VISIBILITY_INTERNAL,
                author=request.user.contributor,
                regarding_content_type=ContentType.objects.get_for_model(Submission),
                regarding_object_id=submission.id,
                title="Admission failed email sent",
                description="Email customized with:\n\n"
                + form.cleaned_data["rejection_email_text"],
            )
        submission.refresh_from_db()
        response = HttpResponse()
        # trigger refresh of pool listing
        response["HX-Trigger-After-Settle"] = "search-conditions-updated"
        return response
    context = {
        "submission": submission,
        "form": form,
    }
    return render(
        request,
        "edadmin/incoming/_hx_submission_admission_form.html",
        context,
    )
