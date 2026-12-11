__copyright__ = "Copyright © Stichting SciPost (SciPost Foundation)"
__license__ = "AGPL v3"

import json
from contextlib import nullcontext
from copy import copy
from dataclasses import dataclass

from django.core.paginator import Paginator
from django.db import DataError, transaction
from django.http import Http404, QueryDict
from django.shortcuts import render
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_safe
from journals.api.viewsets.publication import PublicationPublicSearchAPIViewSet
from rest_framework.exceptions import ValidationError
from rest_framework.request import Request
from submissions.api.viewsets.submission import SubmissionPublicSearchAPIViewSet

SEARCH_TABS = {
    "publication": ("Publications", PublicationPublicSearchAPIViewSet),
    "submission": ("Submissions", SubmissionPublicSearchAPIViewSet),
}
PAGE_SIZES = ("8", "16", "32", "64")


@dataclass
class SearchFilter:
    field: str
    lookup: str
    value: str
    active: bool = True

    @property
    def key(self):
        return f"{self.field}__{self.lookup}"

    @property
    def encoded(self):
        return json.dumps([self.field, self.lookup, self.value, self.active])


def read_filters(params, allowed):
    filters = {}
    for encoded in params.getlist("filter"):
        try:
            field, lookup, value, active = json.loads(encoded)
        except (ValueError, TypeError):
            continue
        if (
            all(isinstance(item, str) for item in (field, lookup, value))
            and isinstance(active, bool)
            and value
            and lookup in allowed.get(field, ())
        ):
            item = SearchFilter(field, lookup, value, active)
            filters.setdefault(item.key, item)
    return filters


def search_results(request, view, params, page_number, per_page, uses_regex):
    api_request = copy(request)
    api_request.GET = params
    view.request = Request(api_request)
    try:
        # Keep a rejected PostgreSQL pattern from aborting an enclosing transaction.
        with transaction.atomic() if uses_regex else nullcontext():
            results = view.filter_queryset(view.get_queryset())
            if isinstance(view, SubmissionPublicSearchAPIViewSet):
                results = results.select_related("preprint")
            paginator = Paginator(results, per_page)
            page = paginator.get_page(page_number)
            page_links = list(
                paginator.get_elided_page_range(page.number, on_each_side=2)
            )
            page.object_list = list(page.object_list)
    except ValidationError:
        return {
            "error": "Enter a valid value for the selected search field and lookup."
        }
    except DataError as error:
        if getattr(error.__cause__, "sqlstate", None) != "2201B":
            raise
        return {"error": "Enter a valid regular expression."}
    return {"page": page, "page_links": page_links}


def search_panel(request, tab, *, load_results):
    _, view_type = SEARCH_TABS[tab]
    view = view_type()
    params = request.GET if load_results else QueryDict()
    action = params.get("action", "")
    mode = (
        action.removeprefix("mode-")
        if action in {"mode-basic", "mode-advanced"}
        else params.get("mode")
    )
    mode = "advanced" if mode == "advanced" else "basic"
    per_page = params.get("per_page", "16")
    if per_page not in PAGE_SIZES:
        per_page = "16"

    query = "" if action == "clear-basic" else request.GET.get("q", "")
    fields = {
        **view.filterset_class.get_fields(),
        **{
            field: spec["lookups"]
            for field, spec in getattr(view, "extra_filters", {}).items()
        },
    }
    filters = read_filters(params, fields)
    operation, _, key = action.partition(":")
    if operation == "toggle" and key in filters:
        filters[key].active = not filters[key].active
    elif operation == "remove":
        filters.pop(key, None)

    draft = SearchFilter(
        params.get("field", ""),
        params.get("lookup", ""),
        "" if action == "clear-value" else params.get("value", ""),
    )
    lookups = [
        lookup
        for lookup in fields.get(draft.field, ())
        if f"{draft.field}__{lookup}" not in filters
    ]
    if draft.lookup not in lookups:
        draft.lookup = next(iter(lookups), "")

    context = {
        "tab": tab,
        "mode": mode,
        "q": query,
        "basic_fields": ", ".join(
            field.replace("_", " ").title() for field in view.search_fields
        ),
        "fields": [
            (field, field.replace("__", "/").replace("_", " ").title())
            for field in fields
        ],
        "filters": filters.values(),
        "draft": draft,
        "lookups": lookups,
        "per_page": per_page,
        "page_sizes": PAGE_SIZES,
        "load_results": load_results,
    }
    if load_results:
        search_params = QueryDict(mutable=True)
        if mode == "basic":
            search_params["search"] = query
            active = [SearchFilter("", "icontains", query)] if query else []
        else:
            active = [item for item in filters.values() if item.active]
            if draft.lookup and draft.value:
                active.append(draft)
            search_params.update({item.key: item.value for item in active})
        context.update(
            search_results(
                request,
                view,
                search_params,
                params.get("page"),
                int(per_page),
                uses_regex=any(item.lookup in {"regex", "iregex"} for item in active),
            )
        )
        if (
            mode == "advanced"
            and action == "add"
            and draft.lookup
            and draft.value
            and "error" not in context
        ):
            filters[draft.key] = draft
            context.update(draft=SearchFilter("", "", ""), lookups=[])
        context["highlights"] = [
            (
                item.value,
                item.lookup in {"contains", "exact", "regex"},
                item.lookup in {"regex", "iregex"},
            )
            for item in active
        ]
    return context


@require_safe
@cache_control(private=True)
def search(request):
    active_tab = request.GET.get("tab")
    if active_tab not in SEARCH_TABS:
        active_tab = "publication"
    panels = [
        {"label": label, **search_panel(request, tab, load_results=tab == active_tab)}
        for tab, (label, _) in SEARCH_TABS.items()
    ]
    return render(
        request, "search/search.html", {"panels": panels, "active_tab": active_tab}
    )


@require_safe
@cache_control(private=True)
def search_fragment(request, tab):
    if tab not in SEARCH_TABS:
        raise Http404
    template = (
        "_results.html" if request.GET.get("part") == "results" else "_panel.html"
    )
    return render(
        request,
        f"search/{template}",
        {"panel": search_panel(request, tab, load_results=True)},
    )
