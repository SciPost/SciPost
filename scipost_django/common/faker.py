__copyright__ = "Copyright © Stichting SciPost (SciPost Foundation)"
__license__ = "AGPL v3"

import random
from datetime import UTC, date, datetime, timedelta
from typing import TypeVar

from django.db.models import Model, QuerySet
from django.utils.timezone import make_aware
from factory.declarations import LazyAttribute, SelfAttribute
from faker import Faker
from faker.providers import BaseProvider

K = TypeVar("K")
V = TypeVar("V")


class LazyRandEnum(LazyAttribute):
    """
    Define a lazy attribute that takes a random value from a Django enum.
    The Django enum is a list of two-tuples, where the first element is the
    value and the second element is the human-readable name.
    The attribute evaluates to the value, not the human-readable name.
    """

    def __init__(
        self,
        enum: list[tuple[K, V]] | tuple[tuple[K, V], ...],
        repeat: int = 1,
        *args,
        **kwargs,
    ):
        self.enum = enum
        self.repeat = repeat
        super().__init__(*args, **kwargs, function=self._random_choice_from_enum)

    def _random_choice_from_enum(self, _):
        if self.repeat == 1:
            return random.choice(self.enum)[0]
        else:
            return [random.choice(self.enum)[0] for _ in range(self.repeat)]


class LazyRandInstance(LazyAttribute):
    """
    Define a lazy attribute that takes a random instance from a Django model.
    The first argument can be either the model class or a query set.
    The second argument is the number of instances to return.
    """

    def __init__(
        self, model_qs: Model | QuerySet[Model], repeat: int = 1, *args, **kwargs
    ):
        self.qs = model_qs if isinstance(model_qs, QuerySet) else model_qs.objects.all()
        self.repeat = repeat
        super().__init__(*args, **kwargs, function=self._random_instance)

    def _random_instance(self, _):
        if self.repeat == 1:
            return self.qs.order_by("?").first()
        else:
            return self.qs.order_by("?")[: self.repeat]


class LazyObjectCount(LazyAttribute):
    """
    Define a lazy attribute that returns the total number of objects of a model.
    """

    def __init__(self, model, *args, **kwargs):
        self.model = model
        self.offset = kwargs.pop("offset", 0)

        super().__init__(*args, **kwargs, function=self._get_object_count)

    def _get_object_count(self, _):
        return self.model.objects.count() + self.offset


class LazyAwareDate(LazyAttribute):
    """
    Define a lazy attribute that returns a timezone-aware random date from a Faker provider.
    """

    def __init__(self, provider, *args, **kwargs):
        self.provider = provider

        super().__init__(function=lambda _: self.generate_aware_date(*args, **kwargs))

    def _generate_date(self, *args, **kwargs):
        return getattr(fake, self.provider)(*args, **kwargs)

    @staticmethod
    def _convert_to_datetime(date):
        return datetime.combine(date, datetime.min.time())

    def generate_aware_date(self, *args, **kwargs):
        return make_aware(
            self._convert_to_datetime(self._generate_date(*args, **kwargs))
        )


class LazyAwareDateOffset(SelfAttribute):
    """
    Define a lazy attribute that returns a timezone-aware random date(time) from an attribute of the object plus an offset.
    The offset is expected to be a string like "+1y" or "-6m".
    """

    def __init__(
        self,
        date_attr: str,
        offset: str | None = None,
    ):
        super().__init__(date_attr)
        self.offset = offset or "+0d"

    def evaluate(self, instance, step, extra):
        base_date = super().evaluate(instance, step, extra)
        if not isinstance(base_date, (date, datetime)):
            raise TypeError(f"Evaluation of {self} must result in a date or datetime")
        return self.generate_aware_datetime(base_date, fake.time_delta(self.offset))

    def generate_aware_datetime(
        self, start_date: date | datetime, time_delta: timedelta
    ):
        convert_to_datetime = not isinstance(start_date, datetime)

        if convert_to_datetime:
            start_date = datetime.combine(start_date, datetime.min.time())
            datetime_with_offset = start_date + time_delta
            datetime_with_offset = datetime_with_offset.date()
        else:
            datetime_with_offset = start_date + time_delta
            if datetime_with_offset.tzinfo is None:
                datetime_with_offset = make_aware(datetime_with_offset, timezone=UTC)

        return datetime_with_offset


class DurationProvider(BaseProvider):
    def duration(self):
        seconds = self.random_int(min=0, max=86400)
        return timedelta(seconds=seconds)


class TZAwareDateAccessor:
    """
    Accessor to modify providers to return timezone-aware dates.
    """

    def __init__(self, parent_obj):
        def aware_wrapper(func):
            def wrapper(*args, **kwargs):
                faker_date = func(*args, **kwargs)
                faker_datetime = datetime.combine(faker_date, datetime.min.time())

                return make_aware(faker_datetime, timezone=UTC)

            return wrapper

        # create a new attribute on self for each method of parent object
        # where each attribute is a method that returns a timezone-aware date
        for attr in dir(parent_obj):
            if attr.startswith("date"):
                setattr(self, attr, aware_wrapper(func=getattr(parent_obj, attr)))


def _get_random_instance(model_qs: Model | QuerySet[Model], repeat: int = 1):
    qs = model_qs if isinstance(model_qs, QuerySet) else model_qs.objects.all()
    if repeat == 1:
        return qs.order_by("?").first()
    else:
        return qs.order_by("?")[:repeat]


fake = Faker()
fake.add_provider(DurationProvider)

fake.random_instance = _get_random_instance  # pyright: ignore[reportAttributeAccessIssue]
fake.aware = TZAwareDateAccessor(fake)  # pyright: ignore[reportAttributeAccessIssue]
