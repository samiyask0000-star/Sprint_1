from django.contrib import admin
from .models import PantryItem, ShoppingListItem, ConsumptionLog, PasswordResetCode


# Customizes how PantryItem appears in the admin panel
class PantryItemAdmin(admin.ModelAdmin):
    # Columns shown in the item list view
    list_display = ('name', 'user', 'category', 'quantity', 'unit', 'price', 'expiry_date', 'is_low_stock', 'is_expired')

    # Adds filter options in the sidebar
    list_filter = ('category', 'unit')

    # Adds a search box that searches by item name
    search_fields = ('name',)

    # Orders the list by expiry date (soonest first)
    ordering = ('expiry_date',)


class ShoppingListItemAdmin(admin.ModelAdmin):
    list_display = ('name', 'user', 'category', 'quantity_needed', 'unit', 'is_purchased', 'created_at')
    list_filter = ('category', 'is_purchased')
    search_fields = ('name',)


class ConsumptionLogAdmin(admin.ModelAdmin):
    list_display = ('item_name', 'user', 'quantity_used', 'unit', 'date_used')
    list_filter = ('unit',)
    search_fields = ('item_name',)
    ordering = ('-date_used',)


# Registers the models so they appear in the admin panel
admin.site.register(PantryItem, PantryItemAdmin)
admin.site.register(ShoppingListItem, ShoppingListItemAdmin)
admin.site.register(ConsumptionLog, ConsumptionLogAdmin)
admin.site.register(PasswordResetCode)