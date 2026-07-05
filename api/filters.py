import django_filters
from api.models import Visit, User

class DoctorFilter(django_filters.FilterSet):
    name = django_filters.CharFilter(field_name='first_name', lookup_expr='icontains')
    specialization = django_filters.CharFilter(field_name='doctor_profile__specialization', lookup_expr='icontains')
    headquarters = django_filters.NumberFilter(field_name='headquarters__id')
    sub_headquarters = django_filters.NumberFilter(field_name='sub_headquarters__id')
    assigned_mr = django_filters.NumberFilter(field_name='doctor_profile__assigned_mr__id')

    class Meta:
        model = User
        fields = ['name', 'specialization', 'headquarters', 'sub_headquarters', 'assigned_mr']


class VisitFilter(django_filters.FilterSet):
    start_date = django_filters.DateFilter(field_name='visit_date', lookup_expr='gte')
    end_date = django_filters.DateFilter(field_name='visit_date', lookup_expr='lte')
    status = django_filters.ChoiceFilter(choices=Visit.Status.choices)
    mr = django_filters.NumberFilter(field_name='mr__id')
    doctor = django_filters.NumberFilter(field_name='doctor__id')
    headquarters = django_filters.NumberFilter(field_name='doctor__headquarters__id')
    sub_headquarters = django_filters.NumberFilter(field_name='doctor__sub_headquarters__id')

    class Meta:
        model = Visit
        fields = ['status', 'mr', 'doctor', 'headquarters', 'sub_headquarters', 'start_date', 'end_date']
