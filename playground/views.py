import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from django.conf import settings
from django.shortcuts import render
from django.views.decorators.http import require_http_methods

from .forms import GatewayKeyForm, PromptForm


@require_http_methods(["GET", "POST"])
def home(request):
    result = None

    if request.method == "POST":
        form = PromptForm(request.POST)

        if form.is_valid():
            gateway_request = Request(
                f"{settings.GATEWAY_BASE_URL.rstrip('/')}/v1/generate",
                data=json.dumps({"prompt": form.cleaned_data["prompt"]}).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "X-API-Key": form.cleaned_data["gateway_key"],
                },
                method="POST",
            )

            try:
                with urlopen(gateway_request, timeout=30) as response:
                    result = json.load(response)
            except HTTPError as exc:
                if exc.code == 401:
                    form.add_error("gateway_key", "Enter a valid gateway API key.")
                else:
                    form.add_error(None, f"The gateway returned HTTP {exc.code}.")
            except (URLError, TimeoutError, ValueError):
                form.add_error(None, "The gateway did not return a usable response.")
    else:
        form = PromptForm()

    return render(
        request,
        "playground/home.html",
        {"form": form, "result": result},
    )


def fetch_usage(endpoint, gateway_key):
    gateway_request = Request(
        f"{settings.GATEWAY_BASE_URL.rstrip('/')}/v1/usage/{endpoint}",
        headers={"X-API-Key": gateway_key},
    )

    with urlopen(gateway_request, timeout=10) as response:
        return json.load(response)


@require_http_methods(["GET", "POST"])
def usage_dashboard(request):
    summary = None
    recent = []

    if request.method == "POST":
        form = GatewayKeyForm(request.POST)

        if form.is_valid():
            gateway_key = form.cleaned_data["gateway_key"]

            try:
                summary, recent = (
                    fetch_usage("summary", gateway_key),
                    fetch_usage("recent", gateway_key)["requests"],
                )
            except HTTPError as exc:
                if exc.code == 401:
                    form.add_error("gateway_key", "Enter a valid gateway API key.")
                else:
                    form.add_error(None, f"The gateway returned HTTP {exc.code}.")
            except (URLError, TimeoutError, ValueError):
                form.add_error(None, "Could not load usage from the gateway.")
    else:
        form = GatewayKeyForm()

    return render(
        request,
        "playground/usage.html",
        {"form": form, "summary": summary, "recent": recent},
    )