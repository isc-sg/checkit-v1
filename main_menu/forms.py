import bootstrap_datepicker_plus
from django import forms
from bootstrap_datepicker_plus.widgets import DatePickerInput
from .models import Camera, EngineState

__version__ = 2.1


REGIONS = []
for i in range(1, 65):
    REGIONS.append((str(i),str(i)))
# REGIONS = [("1", "1"), ("2", "2"), ("3", "3"), ("4", "4"), ("5", "5"), ("6", "6"), ("7", "7"), ("8", "8")]


class DateForm(forms.Form):
    select_date = forms.DateField(widget=DatePickerInput(options={"format": "%m/%d/%Y"}))


class RegionsForm(forms.Form):
    regions = forms.MultipleChoiceField(required=False, widget=forms.CheckboxSelectMultiple(), choices=REGIONS)


class FilterForm(forms.Form):
    camera_number = forms.IntegerField(widget=forms.NumberInput(attrs={
        "class": "filter-box-background-color"
    }))
    version = forms.IntegerField(widget=forms.NumberInput,label="Reference Image Version Number")


    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs["class"] = field.widget.attrs.get("class", "") + " filter-box-background-color"

class CameraAdminForm(forms.ModelForm):
    class Meta:
        model = Camera
        fields = "__all__"

    def clean(self):
        cleaned_data = super().clean()
        disable = cleaned_data.get("disable")
        reason = cleaned_data.get("disable_reason")

        if disable and not reason:
            self.add_error(
                "disable_reason",
                "Disable reason is required when the camera is disabled."
            )

        return cleaned_data