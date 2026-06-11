from django import forms

from .models import Stream


class StreamForm(forms.ModelForm):
    class Meta:
        model = Stream
        fields = ("title", "category", "description")
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Friday night Q&A…"}),
            "description": forms.Textarea(
                attrs={"rows": 4, "placeholder": "Tell viewers what this stream is about"}),
        }
