from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
from .views import CustomPasswordChangeView

urlpatterns = [

    # logowanie
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),

    # strona główna
    path('', views.home_view, name='home'),

    # import
    path('import/', views.import_view, name='import_data'),

    # I50 priority
    path('I50/priority/', views.category_view, {'category_name': 'I50_PRIORITY'}, name='i50_priority'),
    path('I50/priority/<int:patient_id>/', views.i50_priority_profile_view, name='i50_priority_profile'),

    # I50
    path('I50/profile/', views.i50_patient_profile_view, name='i50_patient_profile'),
    path('I50/<str:stage>/', views.i50_result_view, name='i50_result'),

    # kategorie
    path('delete/<str:category_name>/', views.delete_data_view, name='delete_data'),
    path('<str:category_name>/', views.category_view, name='category'),

    # usuwanie NYHA
    path('nyha/delete/<int:record_id>/', views.confirm_delete_nyha_view, name='confirm_delete_nyha'),

    # pliki
    path('import/manage/', views.manage_files_view, name='manage_files'),
    path('import/delete/<int:file_id>/', views.delete_file_view, name='delete_file'),

    path("profile/settings/", CustomPasswordChangeView.as_view(), name="profile_settings"),
]






