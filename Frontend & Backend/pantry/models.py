from django.db import models
from django.contrib.auth.models import User  # Django's built-in User model, used for login/authentication
from django.utils import timezone  # Used for checking whether a reset code has expired
from datetime import date, timedelta  # Used to calculate expiry/low-stock logic


class PantryItem(models.Model):

    # Dropdown options for the 'category' field.
    # Format: (value_stored_in_database, label_shown_to_user)
    CATEGORY_CHOICES = [
        ('grains', 'Grains'),
        ('dairy', 'Dairy'),
        ('vegetables', 'Vegetables'),
        ('fruits', 'Fruits'),
        ('meat', 'Meat'),
        ('spices', 'Spices'),
        ('beverages', 'Beverages'),
        ('snacks', 'Snacks'),
        ('other', 'Other'),
    ]

    # Dropdown options for the 'unit' field (how the item is measured)
    UNIT_CHOICES = [
        ('kg', 'Kilograms'),
        ('g', 'Grams'),
        ('l', 'Liters'),
        ('ml', 'Milliliters'),
        ('pcs', 'Pieces'),
        ('packs', 'Packs'),
    ]

    # Links this pantry item to the user who owns it.
    # ForeignKey = "this item belongs to one User"
    # on_delete=models.CASCADE = if the user is deleted, delete their items too
    # related_name lets us access a user's items like: request.user.pantry_items.all()
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='pantry_items')

    # Name of the item, e.g. "Rice", "Milk". Max 100 characters.
    name = models.CharField(max_length=100)

    # Category of the item, chosen from CATEGORY_CHOICES above.
    # Defaults to 'other' if not specified.
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='other')

    # How much of the item we have. DecimalField is used instead of a plain
    # number because it avoids rounding errors with values like 1.5 or 2.75.
    quantity = models.DecimalField(max_digits=10, decimal_places=2)

    # Unit of measurement, chosen from UNIT_CHOICES above.
    unit = models.CharField(max_length=10, choices=UNIT_CHOICES, default='pcs')

    # Price paid for this item (used for expenditure tracking on the dashboard).
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)

    # The date the item was purchased.
    purchase_date = models.DateField()

    # The date the item expires.
    expiry_date = models.DateField()

    # The quantity threshold below which this item is considered "low stock".
    # Example: if minimum_quantity = 2 and quantity drops to 2 or below, it's low stock.
    minimum_quantity = models.DecimalField(max_digits=10, decimal_places=2, default=1)

    # Automatically set ONCE, when the item is first created. Never changes after that.
    created_at = models.DateTimeField(auto_now_add=True)

    # Automatically updated EVERY TIME the item is saved (e.g. after an edit).
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        # Controls how this item is displayed as text, e.g. in Django admin.
        # Without this, it would show as "PantryItem object (1)" which isn't useful.
        return f"{self.name} ({self.user.username})"

    # ---------------------------------------------------------
    # "Smart" properties below.
    # These are NOT stored in the database — they are calculated
    # automatically every time they're accessed, based on today's date.
    # This means the status is always accurate without needing manual updates.
    # ---------------------------------------------------------

    @property
    def is_low_stock(self):
        # True if current quantity has dropped to or below the minimum threshold.
        return self.quantity <= self.minimum_quantity

    @property
    def is_expiring_soon(self):
        # True if the expiry date falls within the next 7 days (but hasn't passed yet).
        today = date.today()
        return today <= self.expiry_date <= today + timedelta(days=7)

    @property
    def is_expired(self):
        # True if the expiry date has already passed.
        return self.expiry_date < date.today()

    class Meta:
        # Controls default ordering when items are fetched from the database.
        # Items expiring soonest will appear first, unless overridden elsewhere.
        ordering = ['expiry_date']


class ShoppingListItem(models.Model):
    """
    A simple "things I need to buy" list, separate from PantryItem.
    Kept as its own model (not reusing PantryItem) because a shopping
    list entry doesn't have a purchase date, expiry date, etc. yet —
    it only becomes a real PantryItem once it's actually bought.
    """

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='shopping_list_items')

    name = models.CharField(max_length=100)

    # Reuses the same category/unit choices as PantryItem so the two
    # stay consistent (same dropdown options everywhere in the app).
    category = models.CharField(max_length=20, choices=PantryItem.CATEGORY_CHOICES, default='other')
    quantity_needed = models.DecimalField(max_digits=10, decimal_places=2, default=1)
    unit = models.CharField(max_length=10, choices=PantryItem.UNIT_CHOICES, default='pcs')

    # Ticked off once bought, rather than deleted immediately — this lets
    # the page show a "purchased" section instead of items just vanishing.
    is_purchased = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.user.username})"

    class Meta:
        # Unpurchased items first, newest first within each group.
        ordering = ['is_purchased', '-created_at']


class ConsumptionLog(models.Model):
    """
    A record of "I used some of this item". Logging usage here is what
    lets the app automatically reduce PantryItem.quantity, instead of
    the user having to manually edit the quantity every time.
    """

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='consumption_logs')

    # SET_NULL (not CASCADE) so that deleting a PantryItem keeps the
    # usage history instead of wiping it out. item_name below is a
    # snapshot of the name at logging time, so history still reads
    # correctly even after the original item is gone.
    item = models.ForeignKey(PantryItem, on_delete=models.SET_NULL, null=True, blank=True, related_name='consumption_logs')
    item_name = models.CharField(max_length=100)

    quantity_used = models.DecimalField(max_digits=10, decimal_places=2)
    unit = models.CharField(max_length=10, choices=PantryItem.UNIT_CHOICES, default='pcs')

    # The date the item was actually used (defaults to today, but the
    # user can back-date it, e.g. logging yesterday's cooking).
    date_used = models.DateField(default=date.today)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.quantity_used} {self.unit} of {self.item_name} on {self.date_used}"

    class Meta:
        # Most recent usage first.
        ordering = ['-date_used', '-created_at']

class PasswordResetCode(models.Model):
    """
    A one-time 6-digit code emailed to the user so they can reset their
    password by TYPING A CODE on the site, instead of clicking a link.

    Why this is safer for a student project / demo / early deployment:
    a reset LINK contains the site's domain (e.g. 127.0.0.1:8000). If you
    open that email on a different device than the one running the
    server, the link simply won't load. A CODE has no domain baked into
    it - the user always comes back to your site directly and types the
    code in, so it works the same whether you're testing locally, on a
    projector for your trainer, or after deploying to a real domain.
    """

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reset_codes')
    code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    is_used = models.BooleanField(default=False)

    def is_expired(self):
        # Codes are only valid for 15 minutes, same idea as Django's
        # default link expiry, just shorter since typing 6 digits is fast.
        return timezone.now() > self.created_at + timedelta(minutes=15)

    def __str__(self):
        return f"{self.user.username} - {self.code}"


class Feedback(models.Model):
    """
    Submitted via the Contact Us page. Requires the user to be logged in,
    so we always know exactly who sent it - no separate name/email fields
    needed, we just use the account's own username/email.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='feedback_messages')
    subject = models.CharField(max_length=150)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.user.username}: {self.subject}"
