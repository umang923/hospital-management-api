from rest_framework import permissions
from api.models import User

class IsSuperAdmin(permissions.BasePermission):
    """
    Super Admin has full access to everything.
    """
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.user_type == User.UserType.SUPER_ADMIN

    def has_object_permission(self, request, view, obj):
        return True


class IsHQAdmin(permissions.BasePermission):
    """
    HQ Admin can manage HQ Staff, Sub HQs, and assigned users within their Headquarters.
    """
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.user_type == User.UserType.HQ_ADMIN

    def has_object_permission(self, request, view, obj):
        if not request.user.headquarters:
            return False

        # If checking User/Doctor object
        if isinstance(obj, User):
            if obj.user_type == User.UserType.DOCTOR:
                return obj.headquarters == request.user.headquarters
            # Can manage users belonging to their headquarters, but NOT other HQ Admins or Super Admins
            if obj.user_type in [User.UserType.SUPER_ADMIN, User.UserType.HQ_ADMIN]:
                return obj == request.user # Can manage themselves
            return obj.headquarters == request.user.headquarters

        # If checking Headquarters object
        from api.models import Headquarters, SubHeadquarters, Visit
        if isinstance(obj, Headquarters):
            return obj == request.user.headquarters

        # If checking SubHeadquarters object
        if isinstance(obj, SubHeadquarters):
            return obj.headquarters == request.user.headquarters

        # If checking Visit object
        if isinstance(obj, Visit):
            return obj.doctor.headquarters == request.user.headquarters

        return False


class IsHQStaff(permissions.BasePermission):
    """
    HQ Staff can manage doctors, visits, and reports for their own Headquarters.
    """
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.user_type == User.UserType.HQ_STAFF

    def has_object_permission(self, request, view, obj):
        if not request.user.headquarters:
            return False

        from api.models import Headquarters, SubHeadquarters, Visit
        
        if isinstance(obj, User) and obj.user_type == User.UserType.DOCTOR:
            return obj.headquarters == request.user.headquarters

        if isinstance(obj, Visit):
            return obj.doctor.headquarters == request.user.headquarters

        # HQ staff shouldn't manage Headquarters or SubHeadquarters CRUD directly, 
        # but if they need read access, we check their headquarters.
        if isinstance(obj, (Headquarters, SubHeadquarters)):
            if request.method in permissions.SAFE_METHODS:
                if isinstance(obj, Headquarters):
                    return obj == request.user.headquarters
                return obj.headquarters == request.user.headquarters
            return False

        return False


class IsSubHQStaff(permissions.BasePermission):
    """
    Sub HQ Staff can manage doctors and daily visit reports for their assigned Sub HQ.
    """
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.user_type == User.UserType.SUB_HQ_STAFF

    def has_object_permission(self, request, view, obj):
        if not request.user.sub_headquarters:
            return False

        from api.models import SubHeadquarters, Visit
        
        if isinstance(obj, User) and obj.user_type == User.UserType.DOCTOR:
            return obj.sub_headquarters == request.user.sub_headquarters

        if isinstance(obj, Visit):
            return obj.doctor.sub_headquarters == request.user.sub_headquarters

        if isinstance(obj, SubHeadquarters):
            return obj == request.user.sub_headquarters

        return False


class IsMR(permissions.BasePermission):
    """
    Medical Representative can view assigned doctors, mark visits, and submit daily reports.
    """
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.user_type == User.UserType.MR

    def has_object_permission(self, request, view, obj):
        from api.models import Visit
        
        if isinstance(obj, User) and obj.user_type == User.UserType.DOCTOR:
            return hasattr(obj, 'doctor_profile') and obj.doctor_profile.assigned_mr == request.user

        if isinstance(obj, Visit):
            return obj.mr == request.user

        return False
