__copyright__ = "Copyright © Stichting SciPost (SciPost Foundation)"
__license__ = "AGPL v3"

from uuid import uuid4

import factory
import factory.fuzzy

from common.faker import LazyAwareDateOffset, fake
from submissions.constants import STATUS_RECEIVED

from ..models import iThenticateReport


class iThenticateReportFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = iThenticateReport
        exclude = ("similarity_score",)

    to_submission = factory.SubFactory(
        "submissions.factories.submission.SubmissionFactory"
    )
    uploaded_time = factory.LazyFunction(fake.aware.date_time_this_year)
    generated_time = LazyAwareDateOffset("uploaded_time", "+10m")
    status = STATUS_RECEIVED

    similarity_score = factory.fuzzy.FuzzyInteger(0, 100)
    submission_raw_data = factory.LazyAttribute(
        lambda report: {"id": str(report.sub_id)}
    )
    sub_id = factory.LazyFunction(uuid4)
    report_raw_data = factory.LazyAttribute(
        lambda report: {"overall_match_percentage": report.similarity_score}
    )
