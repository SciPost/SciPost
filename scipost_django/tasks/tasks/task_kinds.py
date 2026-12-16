__copyright__ = "Copyright © Stichting SciPost (SciPost Foundation)"
__license__ = "AGPL v3"


from collections.abc import Collection
from django.db.models import (
    F,
    Q,
    BooleanField,
    CharField,
    DateTimeField,
    Exists,
    IntegerField,
    Max,
    OuterRef,
    QuerySet,
    Subquery,
    Sum,
)
from django.db.models.fields.json import KT
from django.db.models.functions import (
    Cast,
    Coalesce,
    ExtractDay,
    ExtractIsoYear,
    JSONObject,
    Now,
)
from django.urls import reverse_lazy
from django.utils import timezone
from common.utils.db import GetElement, RegexpMatch
from finances.constants import SUBSIDY_RECEIVED, SUBSIDY_WITHDRAWN
from organizations.constants import ORGANIZATION_EVENT_EMAIL_SENT
from organizations.models import ContactPerson
from scipost.templatetags.user_groups import (
    is_active_fellow,
    is_ed_admin,
    is_financial_admin,
)
from guardian.shortcuts import get_objects_for_user
from tasks.tasks.task import TaskKind
from tasks.tasks.task_action import ViewAction
from tasks.tasks.task_elements import TaskBadge

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from django.contrib.auth.models import User


def get_all_task_kinds(user: "User | None" = None) -> Collection[type[TaskKind]]:
    """Return all TaskKind classes, optionally filtered by user eligibility."""
    classes: list[type[TaskKind]] = []
    for cls in globals().values():
        if isinstance(cls, type) and issubclass(cls, TaskKind) and cls != TaskKind:
            cls.user = user
            classes.append(cls)

    # Filter the classes based on user eligibility
    if user is not None:
        classes = [cls for cls in classes if cls.is_user_eligible(user)]

    return classes


##########################
## Financial Admin Tasks
##########################


class ScheduleSubsidyPayments(TaskKind):
    name = "Schedule Subsidy Payments"
    task_title = "Schedule Payments for {object}"
    description = "Schedule payments for subsidies that are not part of a collective."
    actions = [
        ViewAction.default_builder("finances:subsidy_details"),
        ViewAction.default_builder("finances:subsidy_update", "Edit"),
    ]

    @staticmethod
    def is_user_eligible(user):
        return is_financial_admin(user)

    @classmethod
    def get_queryset(cls) -> "QuerySet":
        from finances.models import Subsidy, SubsidyPayment

        return (
            Subsidy.objects.all()
            .annotate(
                payment_sum=Sum("payments__amount"),
                amount_high_bound=1.05 * F("amount"),
                amount_low_bound=0.95 * F("amount"),
                schedule_complete=(
                    Q(payment_sum__gte=F("amount_low_bound"))
                    & Q(payment_sum__lte=F("amount_high_bound"))
                ),
                has_payments=Exists(
                    SubsidyPayment.objects.filter(subsidy=OuterRef("id"))
                ),
                schedule_blank=Q(has_payments=False) & ~Q(amount=0),
            )
            .filter(
                Q(collective__isnull=True)
                & (Q(schedule_blank=True) | Q(schedule_complete=False))
            )
            .exclude(status__in=[SUBSIDY_RECEIVED, SUBSIDY_WITHDRAWN])
            .prefetch_related("organization")
        )

    @staticmethod
    def search_query(text: str) -> Q:
        return Q(organization__name__icontains=text) | Q(
            organization__acronym__icontains=text
        )


class ScheduleSubsidyCollectivePayments(TaskKind):
    name = "Schedule Subsidy Collective Payments"
    task_title = "Schedule Collective Payments for {object}"
    description = "Schedule payments for subsidies that are part of a collective."
    actions = [
        lambda t: ViewAction(
            url=reverse_lazy(
                "finances:subsidy_collective_details",
                kwargs={"collective_id": t.data["object"].pk},
            )
        ),
        lambda t: ViewAction(
            url=reverse_lazy(
                "finances:subsidy_collective_update",
                kwargs={"collective_id": t.data["object"].pk},
            ),
            content="Edit",
        ),
    ]

    @staticmethod
    def is_user_eligible(user):
        return is_financial_admin(user)

    @classmethod
    def get_queryset(cls) -> "QuerySet":
        from finances.models.subsidy import SubsidyCollective

        return (
            SubsidyCollective.objects.all()
            .annotate(
                collective_payment_sum=Sum("subsidies__payments__amount"),
                collective_amount_sum=Sum("subsidies__amount"),
                sum_high_bound=1.05 * F("collective_amount_sum"),
                sum_low_bound=0.95 * F("collective_amount_sum"),
                schedule_complete=(
                    Q(collective_payment_sum__gte=F("sum_low_bound"))
                    & Q(collective_payment_sum__lte=F("sum_high_bound"))
                ),
            )
            .filter(Q(schedule_complete=False))
            .prefetch_related("coordinator")
        )

    @staticmethod
    def search_query(text: str) -> Q:
        return Q(coordinator__name__icontains=text) | Q(
            coordinator__acronym__icontains=text
        )


class SendSubsidyInvoiceTask(TaskKind):
    name = "Send Invoice"
    task_title = "Send Invoice for {object}"
    description = (
        "Send an invoice for a subsidy that has payments without proof of payment."
    )
    actions = [
        ViewAction.default_builder("finances:subsidy_details"),
        ViewAction.default_builder("finances:subsidy_update", "Edit"),
    ]

    @staticmethod
    def is_user_eligible(user):
        return is_financial_admin(user)

    @staticmethod
    def get_task_map(obj) -> dict:
        return {"object": obj, "due_date": obj.due_date}

    @classmethod
    def get_queryset(cls) -> "QuerySet":
        from finances.models import Subsidy, SubsidyPayment
        from finances.constants import SUBSIDY_PROMISED, SUBSIDY_UPTODATE

        return (
            Subsidy.objects.all()
            .annotate(
                due_date=Cast(
                    Subquery(
                        SubsidyPayment.objects.filter(
                            subsidy=OuterRef("id"), proof_of_payment__isnull=True
                        )
                        .order_by("date_scheduled")
                        .values("date_scheduled")[:1]
                    ),
                    DateTimeField(),
                )
            )
            .filter(
                Q(due_date__isnull=False)
                & (Q(status=SUBSIDY_PROMISED) | Q(status=SUBSIDY_UPTODATE))
            )
            .prefetch_related("organization")
        )

    @staticmethod
    def search_query(text: str) -> Q:
        return Q(organization__name__icontains=text) | Q(
            organization__acronym__icontains=text
        )


class CheckSubsidyPaymentTask(TaskKind):
    name = "Check Payment"
    task_title = "Check Payment for {object}"
    description = "Check the payment status for a subsidy that has been invoiced."
    actions = [
        ViewAction.default_builder("finances:subsidy_details"),
        ViewAction.default_builder("finances:subsidy_update", "Edit"),
    ]

    @staticmethod
    def is_user_eligible(user):
        return is_financial_admin(user)

    @staticmethod
    def get_task_map(obj) -> dict:
        return {"object": obj, "due_date": obj.due_date}

    @classmethod
    def get_queryset(cls) -> "QuerySet":
        from finances.models import Subsidy, SubsidyPayment
        from finances.constants import SUBSIDY_INVOICED

        now = timezone.now()

        return (
            Subsidy.objects.all()
            .annotate(
                due_date=Coalesce(
                    Subquery(
                        SubsidyPayment.objects.filter(
                            subsidy=OuterRef("id"), proof_of_payment__isnull=True
                        )
                        .order_by("date_scheduled")
                        .values("date_scheduled")[:1]
                    )
                    + timezone.timedelta(days=31),
                    Cast(now, DateTimeField()),
                ),
            )
            .filter(Q(status=SUBSIDY_INVOICED))
            .prefetch_related("organization")
        )

    @staticmethod
    def search_query(text: str) -> Q:
        return Q(organization__name__icontains=text) | Q(
            organization__acronym__icontains=text
        )


class RenewSponsorshipTask(TaskKind):
    name = "Renew Sponsorship"
    task_title = "Renew Sponsorship for {object}"
    description = "Renew the sponsorship for an organization."
    actions = [
        ViewAction.default_builder("organizations:organization_detail"),
        lambda task: ViewAction(
            url=reverse_lazy(
                "finances:subsidy_sponsorship_create",
                kwargs={"organization_id": task.data["object"].pk},
            ),
            content="Renew",
        ),
    ]
    badges = [
        TaskBadge.default_builder(
            "latest_yearly_sponsorship_amount",
            field_name="Yearly Amount",
            unit="€",
            color_func=lambda v: "success" if v and v >= 5000 else "warning",
        ),
        TaskBadge.default_builder(
            "latest_year_of_sponsorship",
            field_name="Year",
            color_func=lambda v: (
                "success" if v and v >= timezone.now().year else "warning"
            ),
        ),
        TaskBadge.default_builder(
            "days_since_last_email_sent",
            field_name="Contacted",
            unit="d",
            color_func=lambda v: (
                "secondary"
                if v is None
                else "success"
                if v <= 7
                else "warning"
                if v <= 14
                else "danger"
            ),
        ),
        TaskBadge.default_builder(
            "days_since_last_invoice_sent",
            field_name="Invoiced",
            unit="d",
            color_func=lambda v: (
                "danger" if v < 45 else "warning" if v < 90 else "success"
            ),
        ),
        TaskBadge.default_builder(
            "org_domain",
            field_name="Domain",
            color_func=lambda v: "danger" if v is None else "dark",
        ),
    ]

    @staticmethod
    def is_user_eligible(user):
        return is_financial_admin(user)

    @staticmethod
    def get_task_map(obj) -> dict:
        return {"object": obj, "due_date": obj.latest_renewal_action_date}

    @classmethod
    def get_queryset(cls) -> "QuerySet":
        from organizations.models import Organization
        from finances.models import Subsidy

        latest_org_subsidy_subquery = Subsidy.objects.filter(
            organization=OuterRef("id"),
            renewable=True,
            renewed_by__isnull=True,
            collective__isnull=True,
        ).order_by("-date_from")

        subsidy_details = JSONObject(
            id=F("id"),
            is_renewable=F("renewable"),
            renewal_action_date=F("renewal_action_date"),
            # Adjust the date_until by subtracting two days for correct year extraction
            # in the case of mismatched timezones and end-of-year dates.
            year_of_sponsorship=ExtractIsoYear(
                F("date_until") - timezone.timedelta(days=2)
            ),
            sponsorship_amount=(F("amount") * 365.0)
            / (1 + ExtractDay(F("date_until") - F("date_from"))),
        )

        return (
            Organization.objects.all()
            .annotate(
                latest_subsidy_details=Subquery(
                    latest_org_subsidy_subquery.annotate(
                        details=subsidy_details
                    ).values("details")[:1]
                ),
                latest_yearly_sponsorship_amount=Cast(
                    F("latest_subsidy_details__sponsorship_amount"),
                    IntegerField(),
                ),
                latest_year_of_sponsorship=Cast(
                    F("latest_subsidy_details__year_of_sponsorship"),
                    IntegerField(),
                ),
                latest_renewal_action_date=Cast(
                    KT("latest_subsidy_details__renewal_action_date"), DateTimeField()
                ),
                last_email_sent_date=Max(
                    "organizationevent__noted_on",
                    filter=Q(organizationevent__event=ORGANIZATION_EVENT_EMAIL_SENT),
                ),
                last_invoice_sent_date=Max(
                    "subsidies__payments__invoice__date",
                    filter=Q(
                        subsidies__payments__invoice__isnull=False,
                        subsidies__id=Cast(
                            F("latest_subsidy_details__id"),
                            IntegerField(),
                        ),
                    ),
                ),
                days_since_last_email_sent=ExtractDay(
                    Now() - F("last_email_sent_date")
                ),
                days_since_last_invoice_sent=ExtractDay(
                    Now() - F("last_invoice_sent_date")
                ),
                org_domain=GetElement(
                    Coalesce(
                        RegexpMatch(
                            Cast(
                                Subquery(
                                    ContactPerson.objects.filter(
                                        organization=OuterRef("id")
                                    )
                                    .order_by("date_deprecated")
                                    .values("email")[:1]
                                ),
                                output_field=CharField(),
                            ),
                            pattern="[^@]+@(.+)",
                        ),
                        RegexpMatch(
                            Cast(
                                F("ror_json__links__0__value"),
                                output_field=CharField(),
                            ),
                            pattern="https?://(?:www\.)?([^/]+)",
                        ),
                    ),
                    index=1,
                ),
            )
            .filter(latest_renewal_action_date__lte=timezone.now())
        )

    @staticmethod
    def search_query(text: str) -> Q:
        return Q(name__icontains=text) | Q(acronym__icontains=text)


class RenewCollectiveTask(TaskKind):
    name = "Renew Collective Sponsorship"
    task_title = "Renew Collective Sponsorship for {object}"
    description = "Renew the sponsorship for a collective."
    actions = [
        lambda t: ViewAction(
            url=reverse_lazy(
                "finances:subsidy_collective_details",
                kwargs={"collective_id": t.data["object"].pk},
            )
        ),
        lambda task: ViewAction(
            url=reverse_lazy(
                "finances:subsidy_collective_renew",
                kwargs={"collective_id": task.data["object"].pk},
            ),
            content="Renew",
        ),
    ]
    badges = [
        TaskBadge.default_builder(
            "yearly_amount",
            field_name="Yearly Amount",
            unit="€",
            color_func=lambda v: "success" if v and v >= 10000 else "warning",
        ),
        TaskBadge.default_builder(
            "days_since_last_email_sent",
            field_name="Contacted",
            unit="d",
            color_func=lambda v: (
                "secondary"
                if v is None
                else "success"
                if v <= 7
                else "warning"
                if v <= 14
                else "danger"
            ),
        ),
    ]

    @staticmethod
    def is_user_eligible(user):
        return is_financial_admin(user)

    @staticmethod
    def get_task_map(obj) -> dict:
        return {"object": obj, "due_date": obj.due_date}

    @classmethod
    def get_queryset(cls) -> "QuerySet":
        from finances.models import SubsidyCollective, Subsidy

        coordinator_subsidy_subquery = Subsidy.objects.filter(
            organization=OuterRef("coordinator_id"),
            collective=OuterRef("id"),
        )

        return SubsidyCollective.objects.annotate(
            coordinator_subsidy=Subquery(
                coordinator_subsidy_subquery.annotate(
                    details=JSONObject(
                        is_renewable=F("renewable"),
                        renewal_action_date=F("renewal_action_date"),
                        last_email_sent_date=Max(
                            "organization__organizationevent__noted_on",
                            filter=Q(
                                organization__organizationevent__event=ORGANIZATION_EVENT_EMAIL_SENT
                            ),
                        ),
                        duration_days=1 + ExtractDay(F("date_until") - F("date_from")),
                    )
                ).values("details")[:1]
            ),
            is_renewable=Cast(F("coordinator_subsidy__is_renewable"), BooleanField()),
            due_date=Cast(
                KT("coordinator_subsidy__renewal_action_date"), DateTimeField()
            ),
            total_amount=Sum("subsidies__amount"),
            yearly_amount=Cast(
                F("total_amount")
                * 365.0
                / Cast(F("coordinator_subsidy__duration_days"), IntegerField()),
                output_field=IntegerField(),
            ),
            days_since_last_email_sent=ExtractDay(
                Now()
                - Cast(
                    KT("coordinator_subsidy__last_email_sent_date"),
                    DateTimeField(),
                )
            ),
        ).filter(renewed_by__isnull=True, is_renewable=True)

    @staticmethod
    def search_query(text: str) -> Q:
        return Q(name__icontains=text) | Q(coordinator__acronym__icontains=text)


#####################
## Fellow Tasks
#####################


class TreatOngoingAssignmentsTask(TaskKind):
    name = "Treat Ongoing Assignments"
    task_title = "{object}"
    description = "Continue your work for your ongoing editorial assignments."
    template_name = "tasks/kinds/editorial_assignment.html"
    actions = [
        lambda task: ViewAction(
            url=reverse_lazy(
                "submissions:editorial_page",
                kwargs={
                    "identifier_w_vn_nr": task.data[
                        "object"
                    ].submission.preprint.identifier_w_vn_nr
                },
            ),
            content="Editorial page",
        ),
    ]

    @staticmethod
    def is_user_eligible(user):
        return is_active_fellow(user) if user is not None else False

    @classmethod
    def get_queryset(cls) -> "QuerySet":
        from submissions.models.assignment import EditorialAssignment

        if cls.user is None:
            return EditorialAssignment.objects.none()

        return (
            EditorialAssignment.objects.ongoing()
            .filter(to=cls.user.contributor)
            .prefetch_related("submission")
        )

    @staticmethod
    def search_query(text: str) -> Q:
        return (
            Q(submission__title__icontains=text)
            | Q(submission__preprint__identifier_w_vn_nr__icontains=text)
            | Q(submission__author_list__unaccent__icontains=text)
        )


class VetCommentTask(TaskKind):
    name = "Vet Comment"
    task_title = "Vet {object}"
    description = "Vet a comment that has been submitted for approval."
    actions = [
        lambda task: ViewAction(
            url=reverse_lazy(
                "comments:vet_submitted_comment",
                kwargs={"comment_id": task.data["object"].pk},
            ),
            content="Vet",
        ),
    ]

    @staticmethod
    def is_user_eligible(user):
        return (
            is_active_fellow(user) or is_ed_admin(user) if user is not None else False
        )

    @classmethod
    def get_queryset(cls) -> "QuerySet":
        return (
            get_objects_for_user(cls.user, "comments.can_vet_comments")
            .awaiting_vetting()
            .select_related("author__dbuser", "author__profile")
        )

    @staticmethod
    def search_query(text: str) -> Q:
        return (
            Q(author__profile__last_name__unaccent__icontains=text)
            | Q(author__profile__first_name__unaccent__icontains=text)
            | Q(comment_text__icontains=text)
        )


class VetReportTask(TaskKind):
    name = "Vet Report"
    task_title = "Vet {object}"
    description = "Vet a report that has been submitted for approval."
    actions = [
        lambda task: ViewAction(
            url=reverse_lazy(
                "submissions:vet_submitted_report",
                kwargs={"report_id": task.data["object"].pk},
            ),
            content="Vet",
        ),
    ]

    @staticmethod
    def is_user_eligible(user):
        return (
            is_active_fellow(user)
            or is_ed_admin(user)
            or user.has_perm("scipost.can_vet_submitted_reports")
            if user is not None
            else False
        )

    @classmethod
    def get_queryset(cls) -> "QuerySet":
        from submissions.models.report import Report
        from submissions.models.submission import Submission

        if cls.user is None:
            return Report.objects.none()

        qs = Report.objects.all()
        if not cls.user.has_perm("scipost.can_vet_submitted_reports"):
            qs = qs.filter(
                submission__in=Submission.objects.in_pool_filter_for_eic(
                    cls.user, latest=False, historical=True
                )
            )

        return qs.awaiting_vetting().select_related(
            "submission",
            "author__profile",
            "author__dbuser",
        )

    @staticmethod
    def search_query(text: str) -> Q:
        return (
            Q(submission__title__icontains=text)
            | Q(submission__preprint__identifier_w_vn_nr__icontains=text)
            | Q(submission__author_list__unaccent__icontains=text)
        )


class SelectRefereeingCycleTask(TaskKind):
    name = "Select Refereeing Cycle"
    task_title = "Select Refereeing Cycle for {object.title}"
    description = "Select the refereeing cycle for a submission."
    actions = [
        lambda task: ViewAction(
            url=reverse_lazy(
                "submissions:editorial_page",
                kwargs={
                    "identifier_w_vn_nr": task.data[
                        "object"
                    ].preprint.identifier_w_vn_nr
                },
            ),
            content="Editorial page",
        ),
    ]

    @staticmethod
    def is_user_eligible(user):
        return is_active_fellow(user) if user is not None else False

    @classmethod
    def get_queryset(cls) -> "QuerySet":
        from submissions.models.submission import Submission

        if cls.user is None:
            return Submission.objects.none()

        return Submission.objects.filter(
            editor_in_charge=cls.user.contributor,
            refereeing_cycle__isnull=False,
        )

    @staticmethod
    def search_query(text: str) -> Q:
        return (
            Q(title__icontains=text)
            | Q(preprint__identifier_w_vn_nr__icontains=text)
            | Q(author_list__unaccent__icontains=text)
        )
