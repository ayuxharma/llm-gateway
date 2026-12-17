from django import forms


class GatewayKeyForm(forms.Form):
    gateway_key = forms.CharField(
        label="Gateway API key",
        max_length=256,
        widget=forms.PasswordInput(attrs={"autocomplete": "off"}),
    )


class PromptForm(GatewayKeyForm):
    prompt = forms.RegexField(
        label="Prompt",
        regex=r"\S",
        max_length=8_000,
        strip=False,
        widget=forms.Textarea(attrs={"rows": 5}),
        error_messages={"invalid": "Enter a prompt with at least one visible character."},
    )