from django.shortcuts import render, redirect, get_object_or_404
from .models import CategoryData, DataFile, NYHAHistory
from openpyxl import load_workbook
from django.conf import settings
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.contrib import messages
from django.views.decorators.http import require_POST
import os
from django.db.models import Q
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import PasswordChangeView
from django.urls import reverse_lazy

DEFAULT_CATEGORIES = ['E11', 'I50', 'N18', 'I50_PRIORITY']

# ==========================
# HOME
# ==========================
@login_required
def home_view(request):
    db_categories = list(CategoryData.objects.values_list('category', flat=True).distinct())
    categories = DEFAULT_CATEGORIES + [c for c in db_categories if c not in DEFAULT_CATEGORIES]
    return render(request, 'patients/home.html', {'categories': categories})


# ==========================
# CATEGORY VIEW
# ==========================
@login_required
def category_view(request, category_name):

    # ==========================
    # I50 – specjalny widok
    # ==========================

    if category_name == "I50":
        return render(request, 'patients/category.html', {
            'category_name': category_name,
            'is_i50': True
        })


    # ==========================
    # I50_PRIORITY
    # ==========================

    if category_name == "I50_PRIORITY":

        data_list = CategoryData.objects.filter(category="I50_PRIORITY")

        pesel_filter = request.GET.get('pesel_filter', '').strip()
        wynik_filter = request.GET.get('wynik_filter', '').strip()

        if pesel_filter:
            data_list = data_list.filter(data__IDENTYFIKATOR__icontains=pesel_filter)

        if wynik_filter:

            if wynik_filter.lower() == "none":

                data_list = data_list.filter(
                    Q(data__WYNIK__isnull=True) |
                    Q(data__WYNIK__iexact="none")
                )

            else:

                data_list = data_list.filter(data__WYNIK__iexact=wynik_filter)

        return render(request, 'patients/category.html', {
            'category_name': "Pacjenci z rozpoznaniem I50",
            'data': data_list,
            'is_i50': False,
            'is_i50_priority': True
        })


    # ==========================
    # STANDARD – E11, N18
    # ==========================

    data_list = CategoryData.objects.filter(category=category_name)

    pesel_filter = request.GET.get('pesel_filter', '').strip()
    wynik_filter = request.GET.get('wynik_filter', '').strip()


    # filtr PESEL

    if pesel_filter:
        data_list = data_list.filter(data__IDENTYFIKATOR__icontains=pesel_filter)


    # filtr WYNIK

    if wynik_filter:

        if wynik_filter.lower() == "none":

            data_list = data_list.filter(
                Q(data__WYNIK__isnull=True) |
                Q(data__WYNIK__iexact="none")
            )

        else:

            data_list = data_list.filter(data__WYNIK__iexact=wynik_filter)


    return render(request, 'patients/category.html', {
        'category_name': category_name,
        'data': data_list,
        'is_i50': False,
        'is_i50_priority': False
    })
# ==========================
# DELETE DATA
# ==========================
@login_required
def delete_data_view(request, category_name):

    if request.method == 'POST':
        CategoryData.objects.filter(category=category_name).delete()
        return redirect('category', category_name=category_name)

    return render(request, 'patients/confirm_delete.html', {'category_name': category_name})


# ==========================
# I50 – WALIDACJA PESEL
# ==========================

def validate_pesel(pesel):

    if not pesel.isdigit() or len(pesel) != 11:
        return False

    weights = [1,3,7,9,1,3,7,9,1,3]

    checksum = sum(int(pesel[i]) * weights[i] for i in range(10))

    control_digit = (10 - (checksum % 10)) % 10

    return control_digit == int(pesel[10])


def get_latest_i50_file():

    file_path = os.path.join(settings.BASE_DIR, 'data', 'I50.xlsx')

    if os.path.exists(file_path):
        return file_path

    return None


# ==========================
# I50 – WIDOK ETAPU
# ==========================
@login_required
def i50_result_view(request, stage):

    stage = int(stage)

    return render(request, 'patients/i50_result.html', {
        'stage': stage,
        'searched_pesel': None,
        'error_message': None,
        'patient_profile': None
    })


# ==========================
# I50 – PROFIL PACJENTA
# ==========================
@login_required
def i50_patient_profile_view(request):

    searched_pesel = request.GET.get('pesel', '').strip()

    nyha_level_from_get = request.GET.get('nyha_level')

    patient_profile = None
    error_message = None
    suggestion = None
    suggested_drug = None
    grupa_lekow = None
    history = None

    file_path = get_latest_i50_file()

    if not validate_pesel(searched_pesel):
        error_message = "Nieprawidłowy numer PESEL."

    elif not file_path:
        error_message = "Brak zaimportowanego pliku I50."

    else:

        wb = load_workbook(file_path)

        ws = wb.active

        headers = [cell.value for cell in ws[1]]

        for row in ws.iter_rows(min_row=2, values_only=True):

            row_dict = {headers[i]: row[i] for i in range(len(row))}

            ident = row_dict.get("IDENTYFIKATOR")

            if ident is not None:

                ident = str(int(ident)) if isinstance(ident, float) else str(ident)

                if ident == searched_pesel:

                    patient_profile = row_dict

                    grupa_lekow = row_dict.get("GRUPA LEKÓW", "")

                    medication_text = str(grupa_lekow).lower()

                    medication_map = {
                        1: "ACEI/ARB",
                        2: "Beta blockers",
                        3: "Mineralocorticoid receptor antagonists",
                        4: "Diuretics",
                        5: "Flozins"
                    }

                    drug_map = {
                        1: "Perindopril (ACEI) lub Telmisartan (ARB)",
                        2: "Nebivolol",
                        3: "Eplenocard",
                        4: "Torasemid",
                        5: None
                    }

                    taken_categories = []

                    if "acei" in medication_text or "arb" in medication_text:
                        taken_categories.append(1)

                    if "beta" in medication_text:
                        taken_categories.append(2)

                    if "mineralocorticoid" in medication_text:
                        taken_categories.append(3)

                    if "diuret" in medication_text:
                        taken_categories.append(4)

                    if "flozin" in medication_text:
                        taken_categories.append(5)

                    for i in range(1,6):

                        if i not in taken_categories:

                            suggestion = f"Zaleca się przepisanie leku z kategorii {i}. {medication_map[i]} jeśli brak przeciwskazań."

                            suggested_drug = drug_map[i]

                            break

                    if not suggestion:
                        suggestion = "Pacjent przyjmuje wszystkie zalecane grupy leków."

                    try:

                        patient_i50 = CategoryData.objects.get(
                            category="I50",
                            data__IDENTYFIKATOR=searched_pesel
                        )

                    except CategoryData.DoesNotExist:

                        patient_i50 = CategoryData.objects.create(
                            category="I50",
                            patient_name=row_dict.get("PACJENT", "Unknown"),
                            data=row_dict
                        )

                    if nyha_level_from_get:

                        if not patient_i50.nyha_history.filter(nyha_level=int(nyha_level_from_get)).exists():

                            NYHAHistory.objects.create(
                                patient=patient_i50,
                                nyha_level=int(nyha_level_from_get)
                            )

                    history = patient_i50.nyha_history.all().order_by("-added_at")

                    break

        if not patient_profile:

            error_message = "Nie znaleziono pacjenta o podanym PESELu."

    return render(request, 'patients/i50_patient_profile.html', {
        'patient_profile': patient_profile,
        'error_message': error_message,
        'searched_pesel': searched_pesel,
        'suggestion': suggestion,
        'suggested_drug': suggested_drug,
        'grupa_lekow': grupa_lekow,
        'history': history
    })


# ==========================
# POTWIERDZENIE USUNIĘCIA NYHA
# ==========================
@login_required
def confirm_delete_nyha_view(request, record_id):

    record = get_object_or_404(NYHAHistory, id=record_id)

    patient = record.patient
    pesel = patient.data.get("IDENTYFIKATOR", "")

    if request.method == "POST":
        record.delete()
        return redirect(f'/I50/profile/?pesel={pesel}')

    return render(request, 'patients/confirm_delete_nyha.html', {
        'record': record,
        'pesel': pesel
    })


# ==========================
# I50 PRIORITY – PROFIL PACJENTA
# ==========================
@login_required
def i50_priority_profile_view(request, patient_id):

    patient = get_object_or_404(CategoryData, id=patient_id)

    patient_data = patient.data

    pesel = patient_data.get("IDENTYFIKATOR")

    patient_i50, created = CategoryData.objects.get_or_create(
        category="I50",
        data__IDENTYFIKATOR=pesel,
        defaults={
            "patient_name": patient.patient_name,
            "data": patient_data
        }
    )

    history = patient_i50.nyha_history.all().order_by("-added_at")

    suggestion = None
    suggested_drug = None

    grupa_lekow = patient_data.get("GRUPA LEKÓW", "")

    if request.method == "POST":

        nyha_value = request.POST.get("nyha_level")

        if nyha_value:

            NYHAHistory.objects.create(
                patient=patient_i50,
                nyha_level=int(nyha_value)
            )

            return redirect('i50_priority_profile', patient_id=patient.id)

    medication_text = str(grupa_lekow).lower()

    medication_map = {
        1: "ACEI/ARB",
        2: "Beta blockers",
        3: "Mineralocorticoid receptor antagonists",
        4: "Diuretics",
        5: "Flozins"
    }

    drug_map = {
        1: "Perindopril (ACEI) lub Telmisartan (ARB)",
        2: "Nebivolol",
        3: "Eplenocard",
        4: "Torasemid",
        5: None
    }

    taken_categories = []

    if "acei" in medication_text or "arb" in medication_text:
        taken_categories.append(1)

    if "beta" in medication_text:
        taken_categories.append(2)

    if "mineralocorticoid" in medication_text:
        taken_categories.append(3)

    if "diuret" in medication_text:
        taken_categories.append(4)

    if "flozin" in medication_text:
        taken_categories.append(5)

    for i in range(1,6):

        if i not in taken_categories:

            suggestion = f"Zaleca się przepisanie leku z kategorii {i}. {medication_map[i]} jeśli brak przeciwskazań."

            suggested_drug = drug_map[i]

            break

    if not suggestion:

        suggestion = "Pacjent przyjmuje wszystkie zalecane grupy leków."

    return render(request, 'patients/i50_priority_profile.html', {
        'patient_profile': patient_data,
        'history': history,
        'suggestion': suggestion,
        'suggested_drug': suggested_drug,
        'grupa_lekow': grupa_lekow
    })


# ==========================
# IMPORT
# ==========================
@login_required
def import_view(request):

    message = ''

    if request.method == 'POST':

        file = request.FILES.get('file')

        category = request.POST.get('category')

        if category == "I50":

            save_path = os.path.join(settings.BASE_DIR, 'data')

            os.makedirs(save_path, exist_ok=True)

            file_path = os.path.join(save_path, 'I50.xlsx')

            with open(file_path, 'wb+') as destination:

                for chunk in file.chunks():
                    destination.write(chunk)

            return redirect('home')

        wb = load_workbook(file)

        ws = wb.active

        headers = [cell.value for cell in ws[1]]

        for row in ws.iter_rows(min_row=2, values_only=True):

            data_dict = {headers[i]: row[i] for i in range(len(row))}

            # 🔵 NORMALIZACJA WYNIK
            wynik = data_dict.get("WYNIK")

            if wynik is None or str(wynik).strip().lower() in ["none", ""]:
                data_dict["WYNIK"] = "None"

            patient_name = data_dict.get('PACJENT') or 'Unknown'

            CategoryData.objects.create(
                category=category,
                patient_name=patient_name,
                data=data_dict
            )

        return redirect('home')

    return render(request, 'patients/import.html', {
        'categories': DEFAULT_CATEGORIES,
        'message': message
    })


# ==========================
# ZARZĄDZANIE PLIKAMI
# ==========================
@login_required
def manage_files_view(request):

    files = DataFile.objects.all().order_by('-uploaded_at')

    if request.method == 'POST':

        file_id = request.POST.get('file_id')

        file_obj = DataFile.objects.filter(id=file_id).first()

        if file_obj:

            file_obj.file.delete(save=False)

            file_obj.delete()

        return HttpResponseRedirect(reverse('manage_files'))

    return render(request, 'patients/manage_files.html', {'files': files})


# ==========================
# USUWANIE PLIKU
# ==========================
@login_required
def delete_file_view(request, file_id):

    file_obj = get_object_or_404(DataFile, id=file_id)

    if request.method == 'POST':

        category = file_obj.category

        # usuń plik z dysku
        file_obj.file.delete(save=False)

        # usuń rekord pliku
        file_obj.delete()

        # usuń dane pacjentów tej kategorii
        CategoryData.objects.filter(category=category).delete()

        messages.success(
            request,
            f'Plik "{category}" oraz wszystkie dane tej kategorii zostały usunięte.'
        )

        return redirect('manage_files')

    return render(request, 'patients/confirm_delete_file.html', {'file': file_obj})

from django.contrib.auth import update_session_auth_hash
from django.contrib import messages

class CustomPasswordChangeView(PasswordChangeView):

    template_name = "patients/profile_settings.html"
    success_url = reverse_lazy("home")

    def form_valid(self, form):

        response = super().form_valid(form)

        # utrzymanie sesji po zmianie hasła
        update_session_auth_hash(self.request, form.user)

        # komunikat dla użytkownika
        messages.success(self.request, "Hasło zostało pomyślnie zmienione.")

        return response