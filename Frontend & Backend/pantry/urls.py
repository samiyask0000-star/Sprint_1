from django.urls import path
from django.contrib.auth import views as auth_views  # Django's built-in login/logout views
from . import views  # Our own views (we'll write these in the next step)
from .forms import LoginForm

app_name = 'pantry'  # Namespace, so we can refer to these URLs as 'pantry:dashboard' etc.

urlpatterns = [
    # Authentication
    path('register/', views.register_view, name='register'),
        path('login/', views.AdminAwareLoginView.as_view(
        authentication_form=LoginForm
    ), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='pantry:login'), name='logout'),

        # Forgot Password (code-based: user gets a 6-digit code by email,
    # types it on the site along with a new password - no link to click)
    path('password-reset/',
         views.request_reset_code_view,
         name='password_reset'),

    path('password-reset/verify/',
         views.verify_reset_code_view,
         name='password_reset_verify'),

    # Profile / static pages
    path('profile/', views.profile_view, name='profile'),
    path('about/', views.about_view, name='about'),
    path('contact/', views.contact_view, name='contact'),

    # Dashboard
    path('', views.dashboard_view, name='dashboard'),

    # Pantry items - CRUD
    path('items/', views.item_list_view, name='item_list'),
    path('items/add/', views.item_add_view, name='item_add'),
    path('items/<int:pk>/edit/', views.item_edit_view, name='item_edit'),
    path('items/<int:pk>/delete/', views.item_delete_view, name='item_delete'),
    path('items/<int:pk>/log-usage/', views.consumption_log_create_view, name='consumption_log_create'),

    # Alerts
    path('alerts/', views.alerts_view, name='alerts'),

    # Shopping list
    path('shopping-list/', views.shopping_list_view, name='shopping_list'),
    path('shopping-list/add/', views.shopping_list_add_view, name='shopping_list_add'),
    path('shopping-list/<int:pk>/toggle/', views.shopping_list_toggle_view, name='shopping_list_toggle'),
    path('shopping-list/<int:pk>/delete/', views.shopping_list_delete_view, name='shopping_list_delete'),
    path('shopping-list/add-low-stock/', views.shopping_list_add_low_stock_view, name='shopping_list_add_low_stock'),

    # Consumption history
    path('consumption/', views.consumption_history_view, name='consumption_history'),

    # Custom admin panel (superuser only)
    path('admin-panel/', views.admin_dashboard_view, name='admin_dashboard'),
    path('admin-panel/users/', views.admin_users_list_view, name='admin_users_list'),
    path('admin-panel/items/', views.admin_items_list_view, name='admin_items_list'),
    path('admin-panel/shopping-list/', views.admin_shopping_list_view, name='admin_shopping_list'),
    path('admin-panel/consumption/', views.admin_consumption_list_view, name='admin_consumption_list'),
    path('admin-panel/feedback/', views.admin_feedback_list_view, name='admin_feedback_list'),
    path('admin-panel/reset-codes/', views.admin_reset_codes_view, name='admin_reset_codes'),
]