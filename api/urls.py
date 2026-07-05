from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from api.views import (
    HeadquartersViewSet, SubHeadquartersViewSet, UserViewSet, 
    DoctorViewSet, VisitViewSet, DailyReportViewSet, DashboardAPIView, ReportsAPIView
)

router = DefaultRouter()
router.register('headquarters', HeadquartersViewSet, basename='headquarters')
router.register('sub-headquarters', SubHeadquartersViewSet, basename='sub-headquarters')
router.register('users', UserViewSet, basename='users')
router.register('doctors', DoctorViewSet, basename='doctors')
router.register('visits', VisitViewSet, basename='visits')
router.register('daily-reports', DailyReportViewSet, basename='daily-reports')

urlpatterns = [
    # Auth Endpoints
    path('auth/login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # Dashboard & Reports
    path('dashboard/', DashboardAPIView.as_view(), name='dashboard'),
    path('reports/', ReportsAPIView.as_view(), name='reports'),

    # Router Endpoints
    path('', include(router.urls)),
]
