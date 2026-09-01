from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm  # Django's built-in auth forms
from django.contrib.auth.password_validation import validate_password
from .models import PantryItem, ShoppingListItem, ConsumptionLog
import re


# Login form - same behavior as Django's default, just with a friendlier,
# non-technical error message instead of Django's default wording.
class LoginForm(AuthenticationForm):
    error_messages = {
        **AuthenticationForm.error_messages,
        'invalid_login': "Invalid email or password.",
    }


# Registration form - extends Django's built-in UserCreationForm
# to also collect an email address
class RegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    def clean_username(self):
        username = self.cleaned_data.get('username')
        if not re.match(r'^[A-Za-z]+$', username):
            raise forms.ValidationError(
                'Username can only contain letters (no numbers or special characters).'
            )
        return username


    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].help_text = None
        self.fields['password1'].help_text = None
        self.fields['password2'].help_text = None

# Form for adding/editing a pantry item
class PantryItemForm(forms.ModelForm):
    class Meta:
        model = PantryItem
        def clean(self):
         cleaned_data = super().clean()
         purchase_date = cleaned_data.get('purchase_date')
         expiry_date = cleaned_data.get('expiry_date')

         if purchase_date and expiry_date and expiry_date < purchase_date:
            raise forms.ValidationError('Expiry date cannot be before the purchase date.')

         return cleaned_data
        # We exclude 'user' because we'll set it automatically in the view
        # (the logged-in user), not let the user pick it from a dropdown.
        fields = ['name', 'category', 'quantity', 'unit', 'price',
                  'purchase_date', 'expiry_date', 'minimum_quantity']

        # Adds a calendar picker for date fields in the browser
        widgets = {
            'purchase_date': forms.DateInput(attrs={'type': 'date'}),
            'expiry_date': forms.DateInput(attrs={'type': 'date'}),
        }


# Form for adding a shopping list item
class ShoppingListItemForm(forms.ModelForm):
    class Meta:
        model = ShoppingListItem
        # 'user' and 'is_purchased' are set in the view, not by the user
        fields = ['name', 'category', 'quantity_needed', 'unit']


# Form for logging usage of a pantry item ("I used 2 kg of Rice today").
# Note: this form does NOT include 'item' or 'user' - the view sets those,
# since the item is already known from the URL (/items/<pk>/log-usage/).
class ConsumptionLogForm(forms.ModelForm):
    class Meta:
        model = ConsumptionLog
        fields = ['quantity_used', 'unit', 'date_used']
        widgets = {
            'date_used': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, pantry_item=None, **kwargs):
        # pantry_item is passed in from the view so we can validate that
        # the user isn't logging more usage than they actually have.
        super().__init__(*args, **kwargs)
        self.pantry_item = pantry_item
        if pantry_item:
            # Pre-fill the unit with the item's own unit, since usage is
            # almost always logged in the same unit the item is stored in.
            self.fields['unit'].initial = pantry_item.unit

    def clean_quantity_used(self):
        quantity_used = self.cleaned_data['quantity_used']
        if quantity_used <= 0:
            raise forms.ValidationError('Quantity used must be greater than zero.')
        if self.pantry_item and quantity_used > self.pantry_item.quantity:
            raise forms.ValidationError(
                f'You only have {self.pantry_item.quantity} {self.pantry_item.get_unit_display()} of this item.'
            )
        return quantity_used


# Simple (non-model) contact form for the Contact Us page.
class ContactForm(forms.Form):
    subject = forms.CharField(max_length=150)
    message = forms.CharField(widget=forms.Textarea(attrs={'rows': 5}))


# --- Password reset (code-based, not link-based) ---

# Step 1: user types their email, we send them a 6-digit code
class RequestResetCodeForm(forms.Form):
    email = forms.EmailField(label='Email address')


# Step 2: user types the code they received + their new password
class VerifyResetCodeForm(forms.Form):
    email = forms.EmailField(label='Email address')
    code = forms.CharField(max_length=6, label='6-digit code')
    new_password1 = forms.CharField(widget=forms.PasswordInput, label='New password')
    new_password2 = forms.CharField(widget=forms.PasswordInput, label='Confirm new password')

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('new_password1')
        password2 = cleaned_data.get('new_password2')

        if password1 and password2 and password1 != password2:
            self.add_error('new_password2', "The two passwords didn't match.")

        if password1:
            # Reuses Django's built-in password rules (the same ones that
            # apply on registration - e.g. not too short, not too common).
            validate_password(password1)

        return cleaned_data