from django.db import models
from django.db.models import Q, Count
from django.utils import timezone
from rest_framework import viewsets, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import action

from api.models import Headquarters, SubHeadquarters, User, Visit, DailyReport
from api.serializers import (
    HeadquartersSerializer, SubHeadquartersSerializer, 
    UserSerializer, DoctorSerializer, VisitSerializer, DailyReportSerializer
)
from api.permissions import IsSuperAdmin, IsHQAdmin, IsHQStaff, IsSubHQStaff, IsMR
from api.filters import DoctorFilter, VisitFilter


class HeadquartersViewSet(viewsets.ModelViewSet):
    serializer_class = HeadquartersSerializer
    queryset = Headquarters.objects.all()

    def get_permissions(self):
        if self.action in ['create', 'destroy']:
            return [permissions.IsAuthenticated(), IsSuperAdmin()]
        elif self.action in ['update', 'partial_update']:
            return [permissions.IsAuthenticated(), (IsSuperAdmin | IsHQAdmin)()]
        return [permissions.IsAuthenticated(), (IsSuperAdmin | IsHQAdmin | IsHQStaff | IsSubHQStaff | IsMR)()]

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return Headquarters.objects.none()
        
        if user.user_type == User.UserType.SUPER_ADMIN:
            return Headquarters.objects.all()
        elif user.headquarters:
            return Headquarters.objects.filter(id=user.headquarters.id)
        return Headquarters.objects.none()


class SubHeadquartersViewSet(viewsets.ModelViewSet):
    serializer_class = SubHeadquartersSerializer
    queryset = SubHeadquarters.objects.all()

    def get_permissions(self):
        if self.action in ['create', 'destroy', 'update', 'partial_update']:
            return [permissions.IsAuthenticated(), (IsSuperAdmin | IsHQAdmin)()]
        return [permissions.IsAuthenticated(), (IsSuperAdmin | IsHQAdmin | IsHQStaff | IsSubHQStaff | IsMR)()]

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return SubHeadquarters.objects.none()

        if user.user_type == User.UserType.SUPER_ADMIN:
            return SubHeadquarters.objects.all()
        elif user.user_type in [User.UserType.HQ_ADMIN, User.UserType.HQ_STAFF]:
            if user.headquarters:
                return SubHeadquarters.objects.filter(headquarters=user.headquarters)
        elif user.user_type in [User.UserType.SUB_HQ_STAFF, User.UserType.MR]:
            if user.sub_headquarters:
                return SubHeadquarters.objects.filter(id=user.sub_headquarters.id)
            elif user.headquarters:
                return SubHeadquarters.objects.filter(headquarters=user.headquarters)
        return SubHeadquarters.objects.none()

    def perform_create(self, serializer):
        user = self.request.user
        if user.user_type == User.UserType.HQ_ADMIN:
            serializer.save(headquarters=user.headquarters)
        else:
            serializer.save()


class UserViewSet(viewsets.ModelViewSet):
    serializer_class = UserSerializer
    queryset = User.objects.all()

    def get_permissions(self):
        if self.action in ['create', 'destroy', 'update', 'partial_update']:
            return [permissions.IsAuthenticated(), (IsSuperAdmin | IsHQAdmin)()]
        return [permissions.IsAuthenticated(), (IsSuperAdmin | IsHQAdmin | IsHQStaff | IsSubHQStaff | IsMR)()]

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return User.objects.none()

        # Exclude DOCTORs from user listing
        qs = User.objects.exclude(user_type=User.UserType.DOCTOR)

        if user.user_type == User.UserType.SUPER_ADMIN:
            return qs.order_by('id')
        elif user.user_type == User.UserType.HQ_ADMIN:
            return qs.filter(
                Q(headquarters=user.headquarters) & 
                ~Q(user_type=User.UserType.SUPER_ADMIN)
            ).order_by('id')
        else:
            return User.objects.filter(id=user.id).order_by('id')

    @action(detail=False, methods=['get', 'put', 'patch'], url_path='me')
    def me(self, request):
        serializer = self.get_serializer(request.user)
        if request.method in ['PUT', 'PATCH']:
            serializer = self.get_serializer(request.user, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
        return Response(serializer.data)

    def create(self, request, *args, **kwargs):
        user = request.user
        if user.user_type == User.UserType.HQ_ADMIN:
            user_type = request.data.get('user_type')
            if user_type in [User.UserType.SUPER_ADMIN, User.UserType.HQ_ADMIN]:
                return Response(
                    {"detail": "You do not have permission to create Super Admin or HQ Admin accounts."},
                    status=status.HTTP_403_FORBIDDEN
                )
        return super().create(request, *args, **kwargs)

    def perform_create(self, serializer):
        user = self.request.user
        if user.user_type == User.UserType.HQ_ADMIN:
            serializer.save(headquarters=user.headquarters)
        else:
            serializer.save()


class DoctorViewSet(viewsets.ModelViewSet):
    serializer_class = DoctorSerializer
    queryset = User.objects.filter(user_type=User.UserType.DOCTOR)
    filterset_class = DoctorFilter
    search_fields = ['first_name', 'last_name', 'email']
    ordering_fields = ['first_name', 'id']

    def get_permissions(self):
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            return [permissions.IsAuthenticated(), (IsSuperAdmin | IsHQAdmin | IsHQStaff | IsSubHQStaff)()]
        return [permissions.IsAuthenticated(), (IsSuperAdmin | IsHQAdmin | IsHQStaff | IsSubHQStaff | IsMR)()]

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return User.objects.none()

        qs = User.objects.filter(user_type=User.UserType.DOCTOR)

        if user.user_type == User.UserType.SUPER_ADMIN:
            return qs.order_by('id')
        elif user.user_type in [User.UserType.HQ_ADMIN, User.UserType.HQ_STAFF]:
            return qs.filter(headquarters=user.headquarters).order_by('id')
        elif user.user_type == User.UserType.SUB_HQ_STAFF:
            return qs.filter(sub_headquarters=user.sub_headquarters).order_by('id')
        elif user.user_type == User.UserType.MR:
            return qs.filter(doctor_profile__assigned_mr=user).order_by('id')
        return User.objects.none()

    def perform_create(self, serializer):
        user = self.request.user
        if user.user_type in [User.UserType.HQ_ADMIN, User.UserType.HQ_STAFF]:
            serializer.save(headquarters=user.headquarters)
        elif user.user_type == User.UserType.SUB_HQ_STAFF:
            serializer.save(
                sub_headquarters=user.sub_headquarters,
                headquarters=user.sub_headquarters.headquarters
            )
        else:
            serializer.save()


class VisitViewSet(viewsets.ModelViewSet):
    serializer_class = VisitSerializer
    queryset = Visit.objects.all()
    filterset_class = VisitFilter
    search_fields = ['doctor__first_name', 'doctor__last_name', 'purpose', 'notes']
    ordering_fields = ['visit_date', 'status', 'created_at']

    def get_permissions(self):
        return [permissions.IsAuthenticated(), (IsSuperAdmin | IsHQAdmin | IsHQStaff | IsSubHQStaff | IsMR)()]

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return Visit.objects.none()

        if user.user_type == User.UserType.SUPER_ADMIN:
            return Visit.objects.all().order_by('id')
        elif user.user_type in [User.UserType.HQ_ADMIN, User.UserType.HQ_STAFF]:
            return Visit.objects.filter(doctor__headquarters=user.headquarters).order_by('id')
        elif user.user_type == User.UserType.SUB_HQ_STAFF:
            return Visit.objects.filter(doctor__sub_headquarters=user.sub_headquarters).order_by('id')
        elif user.user_type == User.UserType.MR:
            return Visit.objects.filter(mr=user).order_by('id')
        return Visit.objects.none()

    def perform_create(self, serializer):
        user = self.request.user
        if user.user_type == User.UserType.MR:
            doctor = serializer.validated_data.get('doctor')
            profile = getattr(doctor, 'doctor_profile', None)
            if not profile or profile.assigned_mr != user:
                raise permissions.exceptions.PermissionDenied("You can only schedule visits for your assigned doctors.")
            serializer.save(mr=user)
        else:
            serializer.save()

    def update(self, request, *args, **kwargs):
        user = request.user
        if user.user_type == User.UserType.MR:
            instance = self.get_object()
            if instance.mr != user:
                return Response({"detail": "You do not own this visit."}, status=status.HTTP_403_FORBIDDEN)
            
            allowed_fields = ['status', 'notes']
            for field in request.data:
                if field not in allowed_fields:
                    return Response(
                        {"detail": f"As an MR, you are only allowed to modify {', '.join(allowed_fields)}."},
                        status=status.HTTP_403_FORBIDDEN
                    )
        return super().update(request, *args, **kwargs)


class DailyReportViewSet(viewsets.ModelViewSet):
    serializer_class = DailyReportSerializer
    queryset = DailyReport.objects.all()

    def get_permissions(self):
        return [permissions.IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return DailyReport.objects.none()

        qs = DailyReport.objects.all()

        if user.user_type == User.UserType.SUPER_ADMIN:
            return qs.order_by('-report_date')
        elif user.user_type in [User.UserType.HQ_ADMIN, User.UserType.HQ_STAFF]:
            return qs.filter(mr__headquarters=user.headquarters).order_by('-report_date')
        elif user.user_type == User.UserType.SUB_HQ_STAFF:
            return qs.filter(mr__sub_headquarters=user.sub_headquarters).order_by('-report_date')
        elif user.user_type == User.UserType.MR:
            return qs.filter(mr=user).order_by('-report_date')
        return DailyReport.objects.none()

    def perform_create(self, serializer):
        user = self.request.user
        if user.user_type == User.UserType.MR:
            serializer.save(mr=user)
        else:
            serializer.save()

    def update(self, request, *args, **kwargs):
        user = request.user
        instance = self.get_object()
        if user.user_type == User.UserType.MR and instance.mr != user:
            return Response({"detail": "You do not own this report."}, status=status.HTTP_403_FORBIDDEN)
        elif user.user_type not in [User.UserType.SUPER_ADMIN, User.UserType.MR]:
            return Response({"detail": "Only the MR who created this report or Super Admins can edit it."}, status=status.HTTP_403_FORBIDDEN)
        return super().update(request, *args, **kwargs)


class DashboardAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        today = timezone.localdate()

        if user.user_type == User.UserType.SUPER_ADMIN:
            hq_qs = Headquarters.objects.all()
            sub_hq_qs = SubHeadquarters.objects.all()
            doctor_qs = User.objects.filter(user_type=User.UserType.DOCTOR)
            mr_qs = User.objects.filter(user_type=User.UserType.MR)
            visit_qs = Visit.objects.all()
        elif user.user_type in [User.UserType.HQ_ADMIN, User.UserType.HQ_STAFF]:
            hq_qs = Headquarters.objects.filter(id=user.headquarters.id)
            sub_hq_qs = SubHeadquarters.objects.filter(headquarters=user.headquarters)
            doctor_qs = User.objects.filter(user_type=User.UserType.DOCTOR, headquarters=user.headquarters)
            mr_qs = User.objects.filter(user_type=User.UserType.MR, headquarters=user.headquarters)
            visit_qs = Visit.objects.filter(doctor__headquarters=user.headquarters)
        elif user.user_type == User.UserType.SUB_HQ_STAFF:
            hq_qs = Headquarters.objects.filter(id=user.sub_headquarters.headquarters.id)
            sub_hq_qs = SubHeadquarters.objects.filter(id=user.sub_headquarters.id)
            doctor_qs = User.objects.filter(user_type=User.UserType.DOCTOR, sub_headquarters=user.sub_headquarters)
            mr_qs = User.objects.filter(user_type=User.UserType.MR, sub_headquarters=user.sub_headquarters)
            visit_qs = Visit.objects.filter(doctor__sub_headquarters=user.sub_headquarters)
        elif user.user_type == User.UserType.MR:
            hq_qs = Headquarters.objects.filter(id=user.headquarters.id) if user.headquarters else Headquarters.objects.none()
            sub_hq_qs = SubHeadquarters.objects.filter(id=user.sub_headquarters.id) if user.sub_headquarters else SubHeadquarters.objects.none()
            doctor_qs = User.objects.filter(user_type=User.UserType.DOCTOR, doctor_profile__assigned_mr=user)
            mr_qs = User.objects.filter(id=user.id)
            visit_qs = Visit.objects.filter(mr=user)
        else:
            return Response({"detail": "Invalid Role"}, status=status.HTTP_400_BAD_REQUEST)

        total_hqs = hq_qs.count()
        total_sub_hqs = sub_hq_qs.count()
        total_doctors = doctor_qs.count()
        total_mrs = mr_qs.count()
        today_visits = visit_qs.filter(visit_date__date=today).count()
        completed_visits = visit_qs.filter(status=Visit.Status.COMPLETED).count()
        pending_visits = visit_qs.filter(status=Visit.Status.PENDING).count()

        return Response({
            "total_hqs": total_hqs,
            "total_sub_hqs": total_sub_hqs,
            "total_doctors": total_doctors,
            "total_mrs": total_mrs,
            "today_visits": today_visits,
            "completed_visits": completed_visits,
            "pending_visits": pending_visits,
        })


class ReportsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        
        if user.user_type == User.UserType.SUPER_ADMIN:
            visit_qs = Visit.objects.all()
        elif user.user_type in [User.UserType.HQ_ADMIN, User.UserType.HQ_STAFF]:
            visit_qs = Visit.objects.filter(doctor__headquarters=user.headquarters)
        elif user.user_type == User.UserType.SUB_HQ_STAFF:
            visit_qs = Visit.objects.filter(doctor__sub_headquarters=user.sub_headquarters)
        elif user.user_type == User.UserType.MR:
            visit_qs = Visit.objects.filter(mr=user)
        else:
            return Response({"detail": "Invalid Role"}, status=status.HTTP_400_BAD_REQUEST)

        filterset = VisitFilter(request.query_params, queryset=visit_qs)
        if not filterset.is_valid():
            return Response(filterset.errors, status=status.HTTP_400_BAD_REQUEST)
        
        filtered_qs = filterset.qs

        ordering = request.query_params.get('ordering', '-visit_date')
        filtered_qs = filtered_qs.order_by(ordering)

        total_visits = filtered_qs.count()
        completed_visits = filtered_qs.filter(status=Visit.Status.COMPLETED).count()
        pending_visits = filtered_qs.filter(status=Visit.Status.PENDING).count()

        serializer = VisitSerializer(filtered_qs, many=True)

        return Response({
            "summary": {
                "total_visits": total_visits,
                "completed_visits": completed_visits,
                "pending_visits": pending_visits
            },
            "visits": serializer.data
        })
