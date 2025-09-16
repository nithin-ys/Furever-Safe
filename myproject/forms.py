from django import forms
from .models import AdoptionApplication

class AdoptionApplicationForm(forms.ModelForm):
    class Meta:
        model = AdoptionApplication
        fields = [
            'adopter_name',
            'contact_number',
            'email',
            'pet_interested',
            'reason_for_adoption',
            'home_environment',
            'preferred_adoption_date'
        ]
        widgets = {
            'preferred_adoption_date': forms.DateInput(attrs={'type': 'date'}),
            'reason_for_adoption': forms.Textarea(attrs={'rows': 4}),
            'home_environment': forms.Textarea(attrs={'rows': 4}),
        } 