from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import login
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Q, Sum
from django.db.models.functions import TruncMonth
from django.core.mail import send_mail, EmailMessage
from django.conf import settings
from datetime import date, timedelta
import random
from django.contrib.auth.views import LoginView
from django.urls import reverse
from .models import PantryItem, ShoppingListItem, ConsumptionLog, PasswordResetCode, Feedback
from .forms import (
    RegisterForm, PantryItemForm, ShoppingListItemForm, ConsumptionLogForm,
    ContactForm, RequestResetCodeForm, VerifyResetCodeForm,
)


# ---------------------------------------------------------
# Authentication
# ---------------------------------------------------------

def register_view(request):
    # If the form was submitted (POST request)
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()  # Creates the new user account
            login(request, user)  # Logs them in immediately after registering
            messages.success(request, 'Account created successfully! Welcome.')
            return redirect('pantry:dashboard')
    else:
        # If just visiting the page (GET request), show a blank form
        form = RegisterForm()

    return render(request, 'pantry/register.html', {'form': form})

class AdminAwareLoginView(LoginView):
    """
    Same login page as everyone else, but sends superusers straight to
    the Admin Panel instead of the regular user dashboard.
    """
    template_name = 'pantry/login.html'

    def get_success_url(self):
        if self.request.user.is_superuser:
            return reverse('pantry:admin_dashboard')
        return super().get_success_url()

# ---------------------------------------------------------
# Dashboard
# ---------------------------------------------------------

@login_required  # Only logged-in users can access this page
def dashboard_view(request):
    # Only fetch items belonging to the currently logged-in user
    items = PantryItem.objects.filter(user=request.user)

    total_items = items.count()

    # Use Python-side filtering since is_low_stock/is_expiring_soon/is_expired
    # are @property, not real database fields, so they can't be filtered
    # directly in a query.
    low_stock_count = sum(1 for item in items if item.is_low_stock)
    expiring_soon_count = sum(1 for item in items if item.is_expiring_soon)
    expired_count = sum(1 for item in items if item.is_expired)

    # Total spent on pantry items (price x quantity), and a monthly
    # breakdown grouped by purchase month, most recent first.
    total_expenditure = items.aggregate(
        total=Sum('price')
    )['total'] or 0

    monthly_expenditure = (
        items
        .annotate(month=TruncMonth('purchase_date'))
        .values('month')
        .annotate(total=Sum('price'))
        .order_by('-month')
    )

    # A short preview of the items expiring soonest, so the dashboard is
    # actionable at a glance instead of just showing a count. Limited to
    # 5 so it stays a "preview", not a full duplicate of the Alerts page.
    expiring_soon_items = sorted(
        (item for item in items if item.is_expiring_soon or item.is_expired),
        key=lambda item: item.expiry_date
    )[:5]

    # Most recent usage, so returning users see activity, not just numbers.
    recent_usage = ConsumptionLog.objects.filter(user=request.user)[:5]

    context = {
        'total_items': total_items,
        'low_stock_count': low_stock_count,
        'expiring_soon_count': expiring_soon_count,
        'expired_count': expired_count,
        'total_expenditure': total_expenditure,
        'monthly_expenditure': monthly_expenditure,
        'expiring_soon_items': expiring_soon_items,
        'recent_usage': recent_usage,
    }
    return render(request, 'pantry/dashboard.html', context)


# ---------------------------------------------------------
# Pantry Items - CRUD
# ---------------------------------------------------------

@login_required
def item_list_view(request):
    items = PantryItem.objects.filter(user=request.user)

    # Search by name (?q=rice in the URL)
    query = request.GET.get('q')
    if query:
        items = items.filter(name__icontains=query)

    # Filter by category (?category=grains in the URL)
    category = request.GET.get('category')
    if category:
        items = items.filter(category=category)

    context = {
        'items': items,
        'categories': PantryItem.CATEGORY_CHOICES,
        'query': query or '',
        'selected_category': category or '',
    }
    return render(request, 'pantry/item_list.html', context)


@login_required
def item_add_view(request):
    if request.method == 'POST':
        form = PantryItemForm(request.POST)
        if form.is_valid():
            item = form.save(commit=False)  # Don't save to DB yet
            item.user = request.user        # Attach the logged-in user
            item.save()                     # Now save to DB
            messages.success(request, f'"{item.name}" added successfully.')
            return redirect('pantry:item_list')
    else:
        form = PantryItemForm()

    return render(request, 'pantry/item_form.html', {'form': form, 'action': 'Add'})


@login_required
def item_edit_view(request, pk):
    # Only allow editing items that belong to the logged-in user
    item = get_object_or_404(PantryItem, pk=pk, user=request.user)

    if request.method == 'POST':
        form = PantryItemForm(request.POST, instance=item)
        if form.is_valid():
            form.save()
            messages.success(request, f'"{item.name}" updated successfully.')
            return redirect('pantry:item_list')
    else:
        form = PantryItemForm(instance=item)

    return render(request, 'pantry/item_form.html', {'form': form, 'action': 'Edit'})


@login_required
def item_delete_view(request, pk):
    item = get_object_or_404(PantryItem, pk=pk, user=request.user)

    if request.method == 'POST':
        item_name = item.name
        item.delete()
        messages.success(request, f'"{item_name}" deleted.')
        return redirect('pantry:item_list')

    # If GET request, show a confirmation page instead of deleting immediately
    return render(request, 'pantry/item_confirm_delete.html', {'item': item})


# ---------------------------------------------------------
# Alerts
# ---------------------------------------------------------

@login_required
def alerts_view(request):
    items = PantryItem.objects.filter(user=request.user)

    low_stock_items = [item for item in items if item.is_low_stock]
    expiring_soon_items = [item for item in items if item.is_expiring_soon]
    expired_items = [item for item in items if item.is_expired]

    context = {
        'low_stock_items': low_stock_items,
        'expiring_soon_items': expiring_soon_items,
        'expired_items': expired_items,
    }
    return render(request, 'pantry/alerts.html', context)


# ---------------------------------------------------------
# Shopping List
# ---------------------------------------------------------

@login_required
def shopping_list_view(request):
    list_items = ShoppingListItem.objects.filter(user=request.user)
    form = ShoppingListItemForm()
    context = {
        'list_items': list_items,
        'form': form,
    }
    return render(request, 'pantry/shopping_list.html', context)


@login_required
def shopping_list_add_view(request):
    if request.method == 'POST':
        form = ShoppingListItemForm(request.POST)
        if form.is_valid():
            list_item = form.save(commit=False)
            list_item.user = request.user
            list_item.save()
            messages.success(request, f'"{list_item.name}" added to your shopping list.')
    return redirect('pantry:shopping_list')


@login_required
def shopping_list_toggle_view(request, pk):
    # Flips is_purchased on/off. Used for both "mark as bought" and
    # "move back to the list" (in case of a mis-click).
    list_item = get_object_or_404(ShoppingListItem, pk=pk, user=request.user)
    if request.method == 'POST':
        list_item.is_purchased = not list_item.is_purchased
        list_item.save()
    return redirect('pantry:shopping_list')


@login_required
def shopping_list_delete_view(request, pk):
    list_item = get_object_or_404(ShoppingListItem, pk=pk, user=request.user)
    if request.method == 'POST':
        list_item.delete()
        messages.success(request, 'Removed from shopping list.')
    return redirect('pantry:shopping_list')


@login_required
def shopping_list_add_low_stock_view(request):
    # One-click helper: finds every pantry item that is currently low on
    # stock and adds it to the shopping list, skipping anything already
    # on there (by name) so clicking this twice doesn't create duplicates.
    if request.method == 'POST':
        pantry_items = PantryItem.objects.filter(user=request.user)
        low_stock_items = [item for item in pantry_items if item.is_low_stock]

        existing_names = set(
            ShoppingListItem.objects.filter(user=request.user, is_purchased=False)
            .values_list('name', flat=True)
        )

        added_count = 0
        for item in low_stock_items:
            if item.name not in existing_names:
                ShoppingListItem.objects.create(
                    user=request.user,
                    name=item.name,
                    category=item.category,
                    quantity_needed=item.minimum_quantity,
                    unit=item.unit,
                )
                added_count += 1

        if added_count:
            messages.success(request, f'Added {added_count} low-stock item(s) to your shopping list.')
        else:
            messages.success(request, 'No new low-stock items to add.')

    return redirect('pantry:shopping_list')


# ---------------------------------------------------------
# Consumption (usage) tracking
# ---------------------------------------------------------

@login_required
def consumption_log_create_view(request, pk):
    # pk here is the PantryItem being used up, e.g. /items/5/log-usage/
    item = get_object_or_404(PantryItem, pk=pk, user=request.user)

    if request.method == 'POST':
        form = ConsumptionLogForm(request.POST, pantry_item=item)
        if form.is_valid():
            log = form.save(commit=False)
            log.user = request.user
            log.item = item
            log.item_name = item.name  # snapshot, survives if item is later deleted
            log.save()

            # This is the "smart" part: using an item actually reduces
            # how much of it you have left, instead of the user having
            # to go edit the pantry item's quantity by hand.
            item.quantity = item.quantity - log.quantity_used
            item.save()

            messages.success(request, f'Logged {log.quantity_used} {log.get_unit_display()} of "{item.name}" used.')
            return redirect('pantry:item_list')
    else:
        form = ConsumptionLogForm(pantry_item=item)

    return render(request, 'pantry/consumption_log_form.html', {'form': form, 'item': item})


@login_required
def consumption_history_view(request):
    logs = ConsumptionLog.objects.filter(user=request.user)
    return render(request, 'pantry/consumption_history.html', {'logs': logs})


# ---------------------------------------------------------
# Profile / static info pages
# ---------------------------------------------------------

@login_required
def profile_view(request):
    # Shows the logged-in user's own account details and a logout action.
    return render(request, 'pantry/profile.html', {'profile_user': request.user})


def about_view(request):
    # Public page, no login required.
    return render(request, 'pantry/about.html')


@login_required
def contact_view(request):
    # Now requires login, since feedback needs to be tied to a real
    # account - no more manually-typed name/email fields, we already
    # know exactly who's submitting via request.user.
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            subject = form.cleaned_data['subject']
            message_text = form.cleaned_data['message']

            # 1. Save it so it shows up in the admin panel.
            Feedback.objects.create(
                user=request.user,
                subject=subject,
                message=message_text,
            )

            # 2. Still email it too, same as before.
            try:
                email_message = EmailMessage(
                    subject=f"[Feedback] {subject}",
                    body=(
                        f"New feedback from the Contact Us page:\n\n"
                        f"From: {request.user.username} ({request.user.email})\n\n"
                        f"{message_text}"
                    ),
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    to=[settings.EMAIL_HOST_USER],
                    reply_to=[request.user.email] if request.user.email else None,
                )
                email_message.send(fail_silently=False)
            except Exception as e:
                # The feedback is already saved above regardless of whether
                # the email succeeds, so this failure only affects the
                # email copy, not whether the admin panel sees it.
                print(f"[Feedback Email Error] {type(e).__name__}: {e}")

            messages.success(request, 'Thanks for your feedback! We will get back to you soon.')
            return redirect('pantry:contact')
    else:
        form = ContactForm()

    return render(request, 'pantry/contact.html', {'form': form})


# ---------------------------------------------------------
# Custom admin panel (superuser only)
# ---------------------------------------------------------

def _is_admin(user):
    return user.is_authenticated and user.is_superuser


@user_passes_test(_is_admin, login_url='pantry:login')
def admin_dashboard_view(request):
    all_items = PantryItem.objects.all()
    context = {
        'total_users': User.objects.count(),
        'total_items': all_items.count(),
        'low_stock_count': sum(1 for i in all_items if i.is_low_stock),
        'expiring_soon_count': sum(1 for i in all_items if i.is_expiring_soon),
        'expired_count': sum(1 for i in all_items if i.is_expired),
        'total_shopping_items': ShoppingListItem.objects.count(),
        'total_feedback': Feedback.objects.count(),
        'total_reset_codes': PasswordResetCode.objects.count(),
    }
    return render(request, 'pantry/admin_dashboard.html', context)


@user_passes_test(_is_admin, login_url='pantry:login')
def admin_users_list_view(request):
    users = User.objects.all().order_by('-date_joined')
    return render(request, 'pantry/admin_users.html', {'users': users})


@user_passes_test(_is_admin, login_url='pantry:login')
def admin_items_list_view(request):
    items = PantryItem.objects.select_related('user').all()
    return render(request, 'pantry/admin_items.html', {'items': items})


@user_passes_test(_is_admin, login_url='pantry:login')
def admin_shopping_list_view(request):
    shopping_items = ShoppingListItem.objects.select_related('user').all()
    return render(request, 'pantry/admin_shopping_list.html', {'shopping_items': shopping_items})


@user_passes_test(_is_admin, login_url='pantry:login')
def admin_consumption_list_view(request):
    logs = ConsumptionLog.objects.select_related('user').all()
    return render(request, 'pantry/admin_consumption.html', {'logs': logs})


@user_passes_test(_is_admin, login_url='pantry:login')
def admin_feedback_list_view(request):
    feedback_messages = Feedback.objects.select_related('user').all()
    return render(request, 'pantry/admin_feedback_list.html', {
        'feedback_messages': feedback_messages,
    })

@user_passes_test(_is_admin, login_url='pantry:login')
def admin_reset_codes_view(request):
    reset_codes = PasswordResetCode.objects.select_related('user').all().order_by('-created_at')
    return render(request, 'pantry/admin_reset_codes.html', {'reset_codes': reset_codes})
# ---------------------------------------------------------
# Password reset (code-based)
# ---------------------------------------------------------

def request_reset_code_view(request):
    """
    Step 1 of 2. User types their email. If an account with that email
    exists, we generate a random 6-digit code, save it, and email it.
    """
    if request.method == 'POST':
        form = RequestResetCodeForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            user = User.objects.filter(email__iexact=email).first()

            if user:
                code = f"{random.randint(0, 999999):06d}"  # always 6 digits, e.g. "004821"
                PasswordResetCode.objects.create(user=user, code=code)

                # Sending email can fail for reasons that have nothing to do
                # with our code - wrong Gmail App Password, no internet, etc.
                # We catch that here so the site shows a normal error message
                # instead of Django's crash page, which matters a lot when
                # demoing live in front of someone.
                try:
                    send_mail(
                        subject='Your Smart Pantry password reset code',
                        message=(
                            f"Hello {user.username},\n\n"
                            f"Your password reset code is: {code}\n\n"
                            "This code expires in 15 minutes and can only be used once.\n\n"
                            "If you didn't request this, you can safely ignore this email."
                        ),
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[email],
                        fail_silently=False,
                    )
                except Exception as e:
                    # Print the REAL error to your terminal (where runserver
                    # is running) so you/we can see exactly what's wrong,
                    # while the user on the website only sees a friendly
                    # message, not a scary technical one.
                    print(f"[Password Reset Email Error] {type(e).__name__}: {e}")
                    messages.error(
                        request,
                        "We couldn't send the reset email right now. This usually means the "
                        "site's email settings (EMAIL_HOST_USER / EMAIL_HOST_PASSWORD) need to "
                        "be checked. Please try again later or contact the site admin."
                    )
                    return render(request, 'pantry/password_reset_form.html', {'form': form})

            # Same message whether or not the email exists, so this form
            # can't be used to check who does/doesn't have an account here.
            messages.success(request, 'If that email is registered, a reset code has been sent to it.')
            return redirect(f"/password-reset/verify/?email={email}")
    else:
        form = RequestResetCodeForm()

    return render(request, 'pantry/password_reset_form.html', {'form': form})


def verify_reset_code_view(request):
    """
    Step 2 of 2. User enters the code they received + a new password.
    """
    if request.method == 'POST':
        form = VerifyResetCodeForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email']
            code = form.cleaned_data['code']
            user = User.objects.filter(email__iexact=email).first()

            reset_code = None
            if user:
                reset_code = (
                    PasswordResetCode.objects
                    .filter(user=user, code=code, is_used=False)
                    .order_by('-created_at')
                    .first()
                )

            if not reset_code or reset_code.is_expired():
                form.add_error('code', 'That code is invalid or has expired. Please request a new one.')
            else:
                user.set_password(form.cleaned_data['new_password1'])
                user.save()

                # Mark it used so the same code can't be replayed later.
                reset_code.is_used = True
                reset_code.save()

                messages.success(request, 'Your password has been changed. You can now log in.')
                return redirect('pantry:login')
    else:
        # Pre-fill the email if it was passed from step 1
        # (?email=... in the URL), so the user doesn't have to retype it.
        form = VerifyResetCodeForm(initial={'email': request.GET.get('email', '')})

    return render(request, 'pantry/password_reset_verify.html', {'form': form})
